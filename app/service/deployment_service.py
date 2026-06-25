"""Deployment business logic: state machine, async worker, rollback, recovery.

_transition() is the single chokepoint for EVERY status change: pessimistic
lock + state-machine validation + status update + audit log, all in one atomic
transaction. Background entry points (process_deployment, _handle_failure,
_mark_failed, recover_stuck_deployments) open their OWN session via
get_background_db() because they run after the HTTP response is sent.
"""

import asyncio
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import (
    IDEMPOTENCY_KEY_EXPIRE_HOURS,
    STUCK_TIMEOUT_MINUTES,
    DeploymentStatus,
)
from app.core.pagination import PagedResult, PaginationParams, paginate
from app.data.dao.application_dao import ApplicationDAO
from app.data.dao.audit_dao import AuditDAO
from app.data.dao.deployment_dao import DeploymentDAO
from app.data.dao.idempotency_dao import IdempotencyDAO
from app.data.database import get_background_db
from app.domain.entities import AuditEvent, Deployment
from app.domain.rules import DeploymentRules
from app.exception.service_exception import (
    ApplicationNotFoundException,
    DeploymentNotFoundException,
    IdempotencyConflictException,
    InvalidStateTransitionException,
    UnauthorizedException,
)


class DeploymentService:
    def __init__(
        self,
        deployment_dao: DeploymentDAO,
        application_dao: ApplicationDAO,
        audit_dao: AuditDAO,
        idempotency_dao: IdempotencyDAO,
    ):
        self.deployment_dao = deployment_dao
        self.application_dao = application_dao
        self.audit_dao = audit_dao
        self.idempotency_dao = idempotency_dao

    async def create_pending(
        self,
        db: AsyncSession,
        application_id: str,
        version: str,
        environment: str,
        triggered_by: str,
        idempotency_key: str | None = None,
        current_user_email: str | None = None,
    ) -> Deployment:
        if idempotency_key:
            existing = await self.idempotency_dao.get(db, idempotency_key)
            if existing:
                raise IdempotencyConflictException(idempotency_key)

        application = await self.application_dao.get_by_id(
            db, application_id
        )
        if not application:
            raise ApplicationNotFoundException(application_id)
        if current_user_email:
            if application.created_by != current_user_email:
                raise UnauthorizedException(application_id)
        DeploymentRules.validate_application_active(application)

        DeploymentRules.validate_version(version)

        active_count = await self.application_dao.count_active_deployments(
            db, application_id
        )
        DeploymentRules.validate_no_active_deployment(
            active_count, application_id
        )

        latest = await self.deployment_dao.get_latest_deployed(
            db, application_id
        )
        rollback_version = latest.version if latest else None

        DeploymentRules.validate_version_not_deployed(version, latest)

        deployment = await self.deployment_dao.create(
            db,
            application_id=application_id,
            version=version,
            environment=environment,
            triggered_by=triggered_by,
            rollback_version=rollback_version,
        )

        await self.audit_dao.log(
            db,
            AuditEvent(
                entity="Deployment",
                entity_id=deployment.id,
                action="CREATED",
                from_status=None,
                to_status=DeploymentStatus.PENDING.value,
                actor_id=triggered_by,
                metadata={
                    "version": version,
                    "environment": environment,
                    "rollback_version": rollback_version,
                },
                timestamp=datetime.now(timezone.utc),
            ),
        )

        if idempotency_key:
            await self.idempotency_dao.store(
                db,
                key=idempotency_key,
                response={
                    "deployment_id": deployment.id,
                    "status": deployment.status,
                },
                expire_hours=IDEMPOTENCY_KEY_EXPIRE_HOURS,
            )

        await db.commit()
        return deployment

    async def process_deployment(self, deployment_id: str) -> None:
        """Background task entry point. Opens its own session."""
        async with get_background_db() as db:
            try:
                await self._transition(
                    db,
                    deployment_id,
                    DeploymentStatus.DEPLOYING,
                    "worker",
                )
                await self._execute_deploy(db, deployment_id)
                await self._transition(
                    db,
                    deployment_id,
                    DeploymentStatus.DEPLOYED,
                    "worker",
                )
            except InvalidStateTransitionException:
                raise
            except Exception as e:
                await self._handle_failure(
                    deployment_id, error_message=str(e)
                )

    async def _execute_deploy(
        self, db: AsyncSession, deployment_id: str
    ) -> None:
        # In production: call container orchestration API
        # e.g. Kubernetes, DigitalOcean App Platform API.
        await asyncio.sleep(5)
        # Raise exception to simulate failure:
        # raise Exception("Health check failed")

    async def _handle_failure(
        self, deployment_id: str, error_message: str
    ) -> None:
        """Opens its OWN session so rollback always runs in a clean tx."""
        async with get_background_db() as db:
            try:
                await self._transition(
                    db,
                    deployment_id,
                    DeploymentStatus.ROLLING_BACK,
                    "worker",
                    error_message=error_message,
                )
                await self._execute_rollback(db, deployment_id)
                await self._transition(
                    db,
                    deployment_id,
                    DeploymentStatus.ROLLED_BACK,
                    "worker",
                )
            except Exception as rollback_error:
                await self._mark_failed(
                    deployment_id, str(rollback_error)
                )

    async def _execute_rollback(
        self, db: AsyncSession, deployment_id: str
    ) -> None:
        deployment = await self.deployment_dao.get_by_id(db, deployment_id)
        if deployment is None:
            raise DeploymentNotFoundException(deployment_id)
        if not deployment.rollback_version:
            # No rollback version available — caller (_handle_failure) will
            # mark the deployment as FAILED instead of ROLLED_BACK.
            raise Exception("No rollback version available")
        # In production: redeploy rollback_version via orchestration API.
        await asyncio.sleep(3)

    async def _mark_failed(
        self, deployment_id: str, error_message: str
    ) -> None:
        """Opens its own session."""
        async with get_background_db() as db:
            await self.deployment_dao.update_status(
                db,
                deployment_id,
                DeploymentStatus.FAILED.value,
                error_message=error_message,
            )
            await self.audit_dao.log(
                db,
                AuditEvent(
                    entity="Deployment",
                    entity_id=deployment_id,
                    action="FAILED",
                    from_status=DeploymentStatus.ROLLING_BACK.value,
                    to_status=DeploymentStatus.FAILED.value,
                    actor_id="worker",
                    metadata={"error": error_message},
                    timestamp=datetime.now(timezone.utc),
                ),
            )
            await db.commit()

    async def _transition(
        self,
        db: AsyncSession,
        deployment_id: str,
        new_status: DeploymentStatus,
        actor_id: str,
        error_message: str | None = None,
    ) -> Deployment:
        """The core method — called before every single status change."""
        deployment = await self.deployment_dao.get_by_id_for_update(
            db, deployment_id
        )
        if not deployment:
            raise DeploymentNotFoundException(deployment_id)

        # Capture the current status BEFORE the update so the audit log
        # records the true from -> to transition.
        from_status = deployment.status

        DeploymentRules.validate_transition(from_status, new_status.value)

        deployment = await self.deployment_dao.update_status(
            db,
            deployment_id,
            new_status.value,
            error_message=error_message,
        )

        await self.audit_dao.log(
            db,
            AuditEvent(
                entity="Deployment",
                entity_id=deployment_id,
                action="STATUS_CHANGED",
                from_status=from_status,
                to_status=new_status.value,
                actor_id=actor_id,
                metadata={"error": error_message}
                if error_message
                else None,
                timestamp=datetime.now(timezone.utc),
            ),
        )

        await db.commit()
        return deployment

    async def _check_application_ownership(
        self,
        db: AsyncSession,
        application_id: str,
        current_user_email: str,
        resource_id: str,
    ) -> None:
        """A deployment's owner is the owner of its parent application."""
        application = await self.application_dao.get_by_id(
            db, application_id
        )
        if application is None or application.created_by != current_user_email:
            raise UnauthorizedException(resource_id)

    async def get_by_id(
        self,
        db: AsyncSession,
        deployment_id: str,
        current_user_email: str | None = None,
    ) -> Deployment:
        deployment = await self.deployment_dao.get_by_id(db, deployment_id)
        if not deployment:
            raise DeploymentNotFoundException(deployment_id)
        if current_user_email:
            await self._check_application_ownership(
                db,
                deployment.application_id,
                current_user_email,
                deployment_id,
            )
        return deployment

    async def list_by_application(
        self,
        db: AsyncSession,
        application_id: str,
        params: PaginationParams,
        current_user_email: str | None = None,
    ) -> PagedResult[Deployment]:
        if current_user_email:
            await self._check_application_ownership(
                db, application_id, current_user_email, application_id
            )
        items = await self.deployment_dao.get_all_by_application(
            db,
            application_id,
            offset=params.offset(),
            limit=params.limit(),
        )
        total = await self.deployment_dao.count_by_application(
            db, application_id
        )
        return paginate(items, total, params)

    async def get_audit_log(
        self,
        db: AsyncSession,
        deployment_id: str,
        params: PaginationParams,
        current_user_email: str | None = None,
    ) -> PagedResult[AuditEvent]:
        await self.get_by_id(db, deployment_id, current_user_email)
        items = await self.audit_dao.get_by_entity_id(
            db,
            deployment_id,
            offset=params.offset(),
            limit=params.limit(),
        )
        total = await self.audit_dao.count_by_entity_id(db, deployment_id)
        return paginate(items, total, params)

    async def retry(
        self, db: AsyncSession, deployment_id: str, triggered_by: str
    ) -> Deployment:
        deployment = await self.get_by_id(db, deployment_id, triggered_by)
        DeploymentRules.validate_retry(deployment)
        deployment = await self.deployment_dao.update_status(
            db, deployment_id, DeploymentStatus.PENDING.value
        )
        await self.audit_dao.log(
            db,
            AuditEvent(
                entity="Deployment",
                entity_id=deployment_id,
                action="RETRY_REQUESTED",
                from_status=DeploymentStatus.ROLLED_BACK.value,
                to_status=DeploymentStatus.PENDING.value,
                actor_id=triggered_by,
                metadata=None,
                timestamp=datetime.now(timezone.utc),
            ),
        )
        await db.commit()
        return deployment

    async def recover_stuck_deployments(self) -> None:
        """Called on app startup. Opens its own session."""
        async with get_background_db() as db:
            stuck = await self.deployment_dao.get_stuck_deployments(
                db, timeout_minutes=STUCK_TIMEOUT_MINUTES
            )
            for deployment in stuck:
                try:
                    await self._handle_failure(
                        deployment.id,
                        error_message="Recovered from stuck state on startup",
                    )
                except Exception:
                    pass  # log and continue to next
