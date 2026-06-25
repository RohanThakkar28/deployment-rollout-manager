"""Data access for deployments.

SQLAlchemy 2.0 async style. Stateless DAO — the AsyncSession is passed to every
method, never stored. Methods flush but never commit; the service layer owns
transaction boundaries. Returns domain entities, never ORM models.
"""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import (
    IN_PROGRESS_STATUSES,
    STUCK_TIMEOUT_MINUTES,
    DeploymentStatus,
)
from app.data.db_models import DeploymentModel
from app.data.mappings.mappers import to_deployment, to_deployment_list
from app.domain.entities import Deployment
from app.exception.service_exception import DeploymentNotFoundException


class DeploymentDAO:
    def __init__(self) -> None:
        # Stateless: db is passed to every method.
        pass

    async def get_by_id(
        self, db: AsyncSession, deployment_id: str
    ) -> Deployment | None:
        stmt = select(DeploymentModel).where(
            DeploymentModel.id == deployment_id
        )
        result = await db.execute(stmt)
        return to_deployment(result.scalar_one_or_none())

    async def get_by_id_for_update(
        self, db: AsyncSession, deployment_id: str
    ) -> Deployment | None:
        stmt = (
            select(DeploymentModel)
            .where(DeploymentModel.id == deployment_id)
            .with_for_update()
        )
        result = await db.execute(stmt)
        return to_deployment(result.scalar_one_or_none())

    async def get_all_by_application(
        self,
        db: AsyncSession,
        application_id: str,
        offset: int,
        limit: int,
    ) -> list[Deployment]:
        stmt = (
            select(DeploymentModel)
            .where(DeploymentModel.application_id == application_id)
            .order_by(DeploymentModel.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await db.execute(stmt)
        return to_deployment_list(list(result.scalars().all()))

    async def count_by_application(
        self, db: AsyncSession, application_id: str
    ) -> int:
        stmt = (
            select(func.count())
            .select_from(DeploymentModel)
            .where(DeploymentModel.application_id == application_id)
        )
        result = await db.execute(stmt)
        return result.scalar_one()

    async def create(
        self,
        db: AsyncSession,
        application_id: str,
        version: str,
        environment: str,
        triggered_by: str,
        rollback_version: str | None,
    ) -> Deployment:
        model = DeploymentModel(
            id=uuid4().hex,
            application_id=application_id,
            status=DeploymentStatus.PENDING.value,
            version=version,
            environment=environment,
            triggered_by=triggered_by,
            rollback_version=rollback_version,
            error_message=None,
        )
        db.add(model)
        await db.flush()
        await db.refresh(model)
        entity = to_deployment(model)
        assert entity is not None
        return entity

    async def update_status(
        self,
        db: AsyncSession,
        deployment_id: str,
        new_status: str,
        error_message: str | None = None,
    ) -> Deployment:
        stmt = (
            select(DeploymentModel)
            .where(DeploymentModel.id == deployment_id)
            .with_for_update()
        )
        result = await db.execute(stmt)
        model = result.scalar_one_or_none()
        if model is None:
            raise DeploymentNotFoundException(deployment_id)

        model.status = new_status
        if error_message is not None:
            model.error_message = error_message

        await db.flush()
        await db.refresh(model)
        entity = to_deployment(model)
        assert entity is not None
        return entity

    async def get_stuck_deployments(
        self, db: AsyncSession, timeout_minutes: int = STUCK_TIMEOUT_MINUTES
    ) -> list[Deployment]:
        cutoff = datetime.now(timezone.utc) - timedelta(
            minutes=timeout_minutes
        )
        in_progress = [s.value for s in IN_PROGRESS_STATUSES]
        stmt = select(DeploymentModel).where(
            DeploymentModel.status.in_(in_progress),
            DeploymentModel.updated_at < cutoff,
        )
        result = await db.execute(stmt)
        return to_deployment_list(list(result.scalars().all()))

    async def get_latest_deployed(
        self, db: AsyncSession, application_id: str
    ) -> Deployment | None:
        stmt = (
            select(DeploymentModel)
            .where(
                DeploymentModel.application_id == application_id,
                DeploymentModel.status == DeploymentStatus.DEPLOYED.value,
            )
            .order_by(DeploymentModel.created_at.desc())
            .limit(1)
        )
        result = await db.execute(stmt)
        return to_deployment(result.scalar_one_or_none())
