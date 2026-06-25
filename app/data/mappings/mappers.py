"""Pure mapping functions: SQLAlchemy ORM models <-> domain entities.

No business logic here — only field mapping. DAOs call these so the service
layer only ever sees pure-Python dataclasses, never ORM objects.
"""

from typing import Optional

from app.data.db_models import (
    ApplicationModel,
    AuditLogModel,
    DeploymentModel,
    UserModel,
)
from app.domain.entities import (
    Application,
    AuditEvent,
    Deployment,
    User,
)


def to_application(db_model: Optional[ApplicationModel]) -> Optional[Application]:
    if db_model is None:
        return None
    return Application(
        id=db_model.id,
        name=db_model.name,
        description=db_model.description,
        status=db_model.status,
        created_by=db_model.created_by,
        created_at=db_model.created_at,
        updated_at=db_model.updated_at,
        deleted_at=db_model.deleted_at,
    )


def to_deployment(db_model: Optional[DeploymentModel]) -> Optional[Deployment]:
    if db_model is None:
        return None
    return Deployment(
        id=db_model.id,
        application_id=db_model.application_id,
        status=db_model.status,
        version=db_model.version,
        environment=db_model.environment,
        triggered_by=db_model.triggered_by,
        rollback_version=db_model.rollback_version,
        error_message=db_model.error_message,
        created_at=db_model.created_at,
        updated_at=db_model.updated_at,
    )


def to_user(db_model: Optional[UserModel]) -> Optional[User]:
    if db_model is None:
        return None
    return User(
        id=db_model.id,
        email=db_model.email,
        is_active=db_model.is_active,
        created_at=db_model.created_at,
    )


def to_audit_event(db_model: Optional[AuditLogModel]) -> Optional[AuditEvent]:
    if db_model is None:
        return None
    return AuditEvent(
        entity=db_model.entity,
        entity_id=db_model.entity_id,
        action=db_model.action,
        from_status=db_model.from_status,
        to_status=db_model.to_status,
        actor_id=db_model.actor_id,
        metadata=db_model.metadata_,
        timestamp=db_model.created_at,
    )


def to_application_list(
    db_models: list[ApplicationModel],
) -> list[Application]:
    return [to_application(m) for m in db_models if m is not None]  # type: ignore[misc]


def to_deployment_list(
    db_models: list[DeploymentModel],
) -> list[Deployment]:
    return [to_deployment(m) for m in db_models if m is not None]  # type: ignore[misc]


def to_audit_event_list(
    db_models: list[AuditLogModel],
) -> list[AuditEvent]:
    return [to_audit_event(m) for m in db_models if m is not None]  # type: ignore[misc]
