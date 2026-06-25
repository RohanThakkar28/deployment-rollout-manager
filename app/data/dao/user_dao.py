"""Data access for users.

SQLAlchemy 2.0 async style. Stateless DAO — the session is passed to every
method. Methods flush but never commit. Returns domain entities via mappers,
with ONE deliberate exception: get_by_email returns the raw UserModel because
auth_service needs hashed_password, which to_user() intentionally strips.
"""

from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.data.db_models import UserModel
from app.data.mappings.mappers import to_user
from app.domain.entities import User
from app.exception.service_exception import (
    UserAlreadyExistsException,
    UserNotFoundException,
)


class UserDAO:
    def __init__(self) -> None:
        # Stateless: db is passed to every method.
        pass

    async def get_by_id(
        self, db: AsyncSession, user_id: str
    ) -> User | None:
        stmt = select(UserModel).where(
            UserModel.id == user_id,
            UserModel.is_active.is_(True),
        )
        result = await db.execute(stmt)
        return to_user(result.scalar_one_or_none())

    async def get_by_email(
        self, db: AsyncSession, email: str
    ) -> UserModel | None:
        # NOTE: returns the raw ORM model (not a domain entity) so that
        # auth_service can access hashed_password for verification. This is
        # the ONLY DAO method that returns an ORM model.
        stmt = select(UserModel).where(UserModel.email == email)
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    async def create(
        self, db: AsyncSession, email: str, hashed_password: str
    ) -> User:
        existing = await self.get_by_email(db, email)
        if existing is not None:
            raise UserAlreadyExistsException(email)

        model = UserModel(
            id=uuid4().hex,
            email=email,
            hashed_password=hashed_password,
            is_active=True,
        )
        db.add(model)
        await db.flush()
        await db.refresh(model)
        entity = to_user(model)
        assert entity is not None
        return entity

    async def deactivate(self, db: AsyncSession, user_id: str) -> None:
        stmt = select(UserModel).where(UserModel.id == user_id)
        result = await db.execute(stmt)
        model = result.scalar_one_or_none()
        if model is None:
            raise UserNotFoundException(user_id)

        model.is_active = False
        await db.flush()
