"""Data access for applications.

SQLAlchemy 2.0 async style. The DAO is stateless — the AsyncSession is passed
to every method, never stored. Methods flush but never commit; the service
layer owns transaction boundaries. Returns domain entities, never ORM models.
Every read filters deleted_at IS NULL so soft-deleted rows are invisible.
"""

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import ApplicationStatus, DeploymentStatus
from app.data.db_models import ApplicationModel, DeploymentModel
from app.data.mappings.mappers import to_application, to_application_list
from app.domain.entities import Application
from app.exception.service_exception import ApplicationNotFoundException


class ApplicationDAO:
    def __init__(self) -> None:
        # Stateless: no db stored here. db is passed to every method.
        pass

    async def get_by_id(
        self, db: AsyncSession, application_id: str
    ) -> Application | None:
        stmt = select(ApplicationModel).where(
            ApplicationModel.id == application_id,
            ApplicationModel.deleted_at.is_(None),
        )
        result = await db.execute(stmt)
        return to_application(result.scalar_one_or_none())

    async def get_by_name(
        self, db: AsyncSession, name: str
    ) -> Application | None:
        stmt = select(ApplicationModel).where(
            ApplicationModel.name == name,
            ApplicationModel.deleted_at.is_(None),
        )
        result = await db.execute(stmt)
        return to_application(result.scalar_one_or_none())

    async def get_all(
        self, db: AsyncSession, offset: int, limit: int
    ) -> list[Application]:
        stmt = (
            select(ApplicationModel)
            .where(ApplicationModel.deleted_at.is_(None))
            .order_by(ApplicationModel.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await db.execute(stmt)
        return to_application_list(list(result.scalars().all()))

    async def count_all(self, db: AsyncSession) -> int:
        stmt = (
            select(func.count())
            .select_from(ApplicationModel)
            .where(ApplicationModel.deleted_at.is_(None))
        )
        result = await db.execute(stmt)
        return result.scalar_one()

    async def create(
        self,
        db: AsyncSession,
        name: str,
        description: str | None,
        created_by: str,
    ) -> Application:
        model = ApplicationModel(
            id=uuid4().hex,
            name=name,
            description=description,
            status=ApplicationStatus.ACTIVE.value,
            created_by=created_by,
        )
        db.add(model)
        await db.flush()
        await db.refresh(model)
        entity = to_application(model)
        assert entity is not None
        return entity

    async def update(
        self,
        db: AsyncSession,
        application_id: str,
        name: str | None,
        description: str | None,
    ) -> Application:
        stmt = select(ApplicationModel).where(
            ApplicationModel.id == application_id,
            ApplicationModel.deleted_at.is_(None),
        )
        result = await db.execute(stmt)
        model = result.scalar_one_or_none()
        if model is None:
            raise ApplicationNotFoundException(application_id)

        if name is not None:
            model.name = name
        if description is not None:
            model.description = description

        await db.flush()
        await db.refresh(model)
        entity = to_application(model)
        assert entity is not None
        return entity

    async def soft_delete(
        self, db: AsyncSession, application_id: str
    ) -> None:
        stmt = select(ApplicationModel).where(
            ApplicationModel.id == application_id,
            ApplicationModel.deleted_at.is_(None),
        )
        result = await db.execute(stmt)
        model = result.scalar_one_or_none()
        if model is None:
            raise ApplicationNotFoundException(application_id)

        model.deleted_at = datetime.now(timezone.utc)
        await db.flush()

    async def count_active_deployments(
        self, db: AsyncSession, application_id: str
    ) -> int:
        stmt = (
            select(func.count())
            .select_from(DeploymentModel)
            .where(
                DeploymentModel.application_id == application_id,
                DeploymentModel.status == DeploymentStatus.DEPLOYING.value,
            )
        )
        result = await db.execute(stmt)
        return result.scalar_one()
