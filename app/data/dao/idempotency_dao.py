"""Data access for idempotency keys.

SQLAlchemy 2.0 async style. Stateless DAO — the session is passed to every
method. Writes flush but never commit, so the idempotency key is stored in the
same transaction as the request it guards (e.g. deployment creation): if the
operation fails, the key is not persisted and the client can safely retry.
Expired keys (expires_at <= now) are treated as not found.
"""

from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import IDEMPOTENCY_KEY_EXPIRE_HOURS
from app.data.db_models import IdempotencyKeyModel


class IdempotencyDAO:
    def __init__(self) -> None:
        # Stateless: db is passed to every method.
        pass

    async def get(self, db: AsyncSession, key: str) -> dict | None:
        now = datetime.now(timezone.utc)
        stmt = select(IdempotencyKeyModel).where(
            IdempotencyKeyModel.key == key,
            IdempotencyKeyModel.expires_at > now,
        )
        result = await db.execute(stmt)
        model = result.scalar_one_or_none()
        if model is None:
            return None
        return model.response

    async def store(
        self,
        db: AsyncSession,
        key: str,
        response: dict,
        expire_hours: int = IDEMPOTENCY_KEY_EXPIRE_HOURS,
    ) -> None:
        model = IdempotencyKeyModel(
            key=key,
            response=response,
            expires_at=datetime.now(timezone.utc)
            + timedelta(hours=expire_hours),
        )
        db.add(model)
        await db.flush()

    async def exists(self, db: AsyncSession, key: str) -> bool:
        now = datetime.now(timezone.utc)
        stmt = (
            select(func.count())
            .select_from(IdempotencyKeyModel)
            .where(
                IdempotencyKeyModel.key == key,
                IdempotencyKeyModel.expires_at > now,
            )
        )
        result = await db.execute(stmt)
        return result.scalar_one() > 0

    async def cleanup_expired(self, db: AsyncSession) -> int:
        now = datetime.now(timezone.utc)
        stmt = delete(IdempotencyKeyModel).where(
            IdempotencyKeyModel.expires_at < now
        )
        result = await db.execute(stmt)
        await db.flush()
        return result.rowcount
