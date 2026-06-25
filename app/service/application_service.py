"""Application business logic.

No SQLAlchemy query logic here — orchestrates DAOs and domain rules. Every
mutating method writes an audit log and commits in the SAME transaction as the
data change, so a data change without its audit record can never be persisted.
commit() always happens in the service, never in a DAO.
"""

from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import ApplicationStatus
from app.core.pagination import PagedResult, PaginationParams, paginate
from app.data.dao.application_dao import ApplicationDAO
from app.data.dao.audit_dao import AuditDAO
from app.data.dao.deployment_dao import DeploymentDAO
from app.domain.entities import Application, AuditEvent
from app.domain.rules import ApplicationRules
from app.exception.service_exception import (
    ApplicationNameConflictException,
    ApplicationNotFoundException,
    ConcurrentDeploymentException,
    UnauthorizedException,
)


class ApplicationService:
    def __init__(
        self,
        application_dao: ApplicationDAO,
        audit_dao: AuditDAO,
        deployment_dao: DeploymentDAO,
    ):
        self.application_dao = application_dao
        self.audit_dao = audit_dao
        self.deployment_dao = deployment_dao

    def _check_ownership(
        self, application: Application, current_user_email: str
    ) -> None:
        if application.created_by != current_user_email:
            raise UnauthorizedException(application.id)

    async def create(
        self,
        db: AsyncSession,
        name: str,
        description: str | None,
        created_by: str,
    ) -> Application:
        ApplicationRules.validate_name(name)

        existing = await self.application_dao.get_by_name(db, name)
        if existing is not None:
            raise ApplicationNameConflictException(name)

        application = await self.application_dao.create(
            db, name, description, created_by
        )
        await self.audit_dao.log(
            db,
            AuditEvent(
                entity="Application",
                entity_id=application.id,
                action="CREATED",
                from_status=None,
                to_status=ApplicationStatus.ACTIVE.value,
                actor_id=created_by,
                metadata={"name": name},
                timestamp=datetime.now(timezone.utc),
            ),
        )
        await db.commit()
        return application

    async def get_by_id(
        self,
        db: AsyncSession,
        application_id: str,
        current_user_email: str,
    ) -> Application:
        application = await self.application_dao.get_by_id(
            db, application_id
        )
        if application is None:
            raise ApplicationNotFoundException(application_id)
        self._check_ownership(application, current_user_email)
        return application

    async def list_all(
        self, db: AsyncSession, params: PaginationParams
    ) -> PagedResult[Application]:
        items = await self.application_dao.get_all(
            db, offset=params.offset(), limit=params.limit()
        )
        total = await self.application_dao.count_all(db)
        return paginate(items, total, params)

    async def update(
        self,
        db: AsyncSession,
        application_id: str,
        name: str | None,
        description: str | None,
        updated_by: str,
    ) -> Application:
        application = await self.get_by_id(db, application_id, updated_by)
        ApplicationRules.validate_not_deleted(application)

        if name is not None:
            ApplicationRules.validate_name(name)
            existing = await self.application_dao.get_by_name(db, name)
            if existing is not None and existing.id != application_id:
                raise ApplicationNameConflictException(name)

        application = await self.application_dao.update(
            db, application_id, name, description
        )
        await self.audit_dao.log(
            db,
            AuditEvent(
                entity="Application",
                entity_id=application_id,
                action="UPDATED",
                from_status=None,
                to_status=None,
                actor_id=updated_by,
                metadata={"name": name, "description": description},
                timestamp=datetime.now(timezone.utc),
            ),
        )
        await db.commit()
        return application

    async def delete(
        self, db: AsyncSession, application_id: str, deleted_by: str
    ) -> None:
        application = await self.get_by_id(db, application_id, deleted_by)
        ApplicationRules.validate_not_deleted(application)

        active_count = await self.application_dao.count_active_deployments(
            db, application_id
        )
        if active_count > 0:
            raise ConcurrentDeploymentException(application_id)

        await self.application_dao.soft_delete(db, application_id)
        await self.audit_dao.log(
            db,
            AuditEvent(
                entity="Application",
                entity_id=application_id,
                action="DELETED",
                from_status=ApplicationStatus.ACTIVE.value,
                to_status=None,
                actor_id=deleted_by,
                metadata=None,
                timestamp=datetime.now(timezone.utc),
            ),
        )
        await db.commit()

    async def get_deployment_history(
        self,
        db: AsyncSession,
        application_id: str,
        params: PaginationParams,
        current_user_email: str,
    ) -> PagedResult:
        await self.get_by_id(db, application_id, current_user_email)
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
