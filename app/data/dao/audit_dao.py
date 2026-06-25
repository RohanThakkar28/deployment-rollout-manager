"""Append-only data access for audit logs.

By design there is NO update() and NO delete() — append-only is enforced by
the interface, not just convention. SQLAlchemy 2.0 async style. The session is
passed to every method. Writes flush but never commit, so each audit record is
part of the same transaction as the status change it records (atomic together).
"""

from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.data.db_models import AuditLogModel
from app.data.mappings.mappers import to_audit_event, to_audit_event_list
from app.domain.entities import AuditEvent


class AuditDAO:
    def __init__(self) -> None:
        # Stateless: db is passed to every method.
        pass

    async def log(self, db: AsyncSession, event: AuditEvent) -> None:
        model = AuditLogModel(
            id=uuid4().hex,
            entity=event.entity,
            entity_id=event.entity_id,
            action=event.action,
            from_status=event.from_status,
            to_status=event.to_status,
            actor_id=event.actor_id,
            metadata_=event.metadata,
            created_at=event.timestamp,
        )
        db.add(model)
        await db.flush()

    async def get_by_entity_id(
        self,
        db: AsyncSession,
        entity_id: str,
        offset: int = 0,
        limit: int = 50,
    ) -> list[AuditEvent]:
        stmt = (
            select(AuditLogModel)
            .where(AuditLogModel.entity_id == entity_id)
            .order_by(AuditLogModel.created_at.asc())
            .offset(offset)
            .limit(limit)
        )
        result = await db.execute(stmt)
        return to_audit_event_list(list(result.scalars().all()))

    async def get_by_entity_id_and_action(
        self, db: AsyncSession, entity_id: str, action: str
    ) -> list[AuditEvent]:
        stmt = (
            select(AuditLogModel)
            .where(
                AuditLogModel.entity_id == entity_id,
                AuditLogModel.action == action,
            )
            .order_by(AuditLogModel.created_at.asc())
        )
        result = await db.execute(stmt)
        return to_audit_event_list(list(result.scalars().all()))

    async def count_by_entity_id(
        self, db: AsyncSession, entity_id: str
    ) -> int:
        stmt = (
            select(func.count())
            .select_from(AuditLogModel)
            .where(AuditLogModel.entity_id == entity_id)
        )
        result = await db.execute(stmt)
        return result.scalar_one()

    async def get_latest_by_entity_id(
        self, db: AsyncSession, entity_id: str
    ) -> AuditEvent | None:
        stmt = (
            select(AuditLogModel)
            .where(AuditLogModel.entity_id == entity_id)
            .order_by(AuditLogModel.created_at.desc())
            .limit(1)
        )
        result = await db.execute(stmt)
        return to_audit_event(result.scalar_one_or_none())
