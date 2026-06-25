"""SQLAlchemy 2.0 ORM models (Mapped / mapped_column style).

Mapped[str] => NOT NULL, Mapped[str | None] => nullable. These persistence
models are kept separate from the pure-Python domain entities; DAOs translate
between the two via app/data/mappings/mappers.py. hashed_password lives ONLY
on UserModel — never in domain entities or API responses.
"""

from datetime import datetime
from uuid import uuid4

from sqlalchemy import (
    JSON,
    DateTime,
    ForeignKey,
    Index,
    String,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.data.database import Base


class ApplicationModel(Base):
    __tablename__ = "applications"

    id: Mapped[str] = mapped_column(
        primary_key=True, default=lambda: uuid4().hex
    )
    name: Mapped[str] = mapped_column(unique=True, nullable=False)
    description: Mapped[str | None]
    created_by: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(default="ACTIVE")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), onupdate=func.now()
    )
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )

    __table_args__ = (
        Index("ix_applications_status", "status"),
        Index("ix_applications_deleted_at", "deleted_at"),
    )


class DeploymentModel(Base):
    __tablename__ = "deployments"

    id: Mapped[str] = mapped_column(
        primary_key=True, default=lambda: uuid4().hex
    )
    application_id: Mapped[str] = mapped_column(
        ForeignKey("applications.id")
    )
    status: Mapped[str] = mapped_column(default="PENDING")
    version: Mapped[str]
    environment: Mapped[str] = mapped_column(default="production")
    triggered_by: Mapped[str]
    rollback_version: Mapped[str | None]
    error_message: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), onupdate=func.now()
    )

    __table_args__ = (
        Index("ix_deployment_app_status", "application_id", "status"),
        Index("ix_deployments_created_at", "created_at"),
        Index(
            "uix_one_active_deployment",
            "application_id",
            unique=True,
            postgresql_where=text("status = 'DEPLOYING'"),
        ),
    )


class AuditLogModel(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(
        primary_key=True, default=lambda: uuid4().hex
    )
    entity: Mapped[str]
    entity_id: Mapped[str]
    action: Mapped[str]
    from_status: Mapped[str | None]
    to_status: Mapped[str | None]
    actor_id: Mapped[str]
    metadata_: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    __table_args__ = (
        Index("ix_audit_entity_id", "entity_id"),
        Index("ix_audit_logs_created_at", "created_at"),
    )


class IdempotencyKeyModel(Base):
    __tablename__ = "idempotency_keys"

    key: Mapped[str] = mapped_column(primary_key=True)
    response: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    __table_args__ = (Index("ix_idempotency_keys_expires_at", "expires_at"),)


class UserModel(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(
        primary_key=True, default=lambda: uuid4().hex
    )
    email: Mapped[str] = mapped_column(unique=True)
    hashed_password: Mapped[str]
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), onupdate=func.now()
    )

    __table_args__ = (Index("ix_users_email", "email"),)
