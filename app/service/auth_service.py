"""Authentication business logic.

No data-layer (SQLAlchemy query) logic here beyond receiving the session to
pass through to the DAO. login() deliberately raises the SAME
InvalidCredentialsException for every failure mode (unknown email, deactivated
account, wrong password) so attackers cannot enumerate accounts.
"""

import re

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.data.dao.user_dao import UserDAO
from app.domain.entities import User
from app.exception.service_exception import (
    InvalidCredentialsException,
    InvalidEmailException,
    InvalidTokenException,
    UserNotFoundException,
    WeakPasswordException,
)

EMAIL_REGEX = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
MIN_PASSWORD_LENGTH = 8


class AuthService:
    def __init__(self, user_dao: UserDAO):
        self.user_dao = user_dao

    async def register(
        self, db: AsyncSession, email: str, password: str
    ) -> User:
        if not re.match(EMAIL_REGEX, email):
            raise InvalidEmailException(email)
        if len(password) < MIN_PASSWORD_LENGTH:
            raise WeakPasswordException()

        hashed_password = hash_password(password)
        user = await self.user_dao.create(db, email, hashed_password)
        await db.commit()
        return user

    async def login(
        self, db: AsyncSession, email: str, password: str
    ) -> dict:
        user = await self.user_dao.get_by_email(db, email)
        # Always raise the same error regardless of which check fails so
        # the email's existence / account state is never revealed.
        if user is None:
            raise InvalidCredentialsException()
        if not user.is_active:
            raise InvalidCredentialsException()
        if not verify_password(password, user.hashed_password):
            raise InvalidCredentialsException()

        access_token = create_access_token(
            {"sub": user.id, "email": user.email}
        )
        refresh_token = create_refresh_token({"sub": user.id})
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "user_id": user.id,
        }

    async def refresh(
        self, db: AsyncSession, refresh_token: str
    ) -> dict:
        payload = decode_token(refresh_token)
        if payload.get("type") != "refresh":
            raise InvalidTokenException()

        user_id = payload.get("sub")
        if not user_id:
            raise InvalidTokenException()

        user = await self.user_dao.get_by_id(db, user_id)
        if user is None:
            raise UserNotFoundException(user_id)
        if not user.is_active:
            raise InvalidTokenException()

        new_access_token = create_access_token(
            {"sub": user.id, "email": user.email}
        )
        return {
            "access_token": new_access_token,
            "token_type": "bearer",
        }

    async def logout(self, token: str) -> None:
        # Validate the token is well-formed/valid before "logging out".
        decode_token(token)
        # TODO: implement token blacklist (stateless JWT cannot be revoked
        # without persisting revoked tokens in DB/Redis).
        return None
