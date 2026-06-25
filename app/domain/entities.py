from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional


@dataclass
class Application:
    id: str
    name: str
    description: Optional[str]
    status: str
    created_by: str
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime]

    def is_active(self) -> bool:
        return self.deleted_at is None and self.status == "ACTIVE"


@dataclass
class Deployment:
    id: str
    application_id: str
    status: str
    version: str
    environment: str
    triggered_by: str
    rollback_version: Optional[str]
    error_message: Optional[str]
    created_at: datetime
    updated_at: datetime

    def is_terminal(self) -> bool:
        from app.core.constants import TERMINAL_STATUSES

        return self.status in TERMINAL_STATUSES

    def is_stuck(self, timeout_minutes: int = 30) -> bool:
        from app.core.constants import IN_PROGRESS_STATUSES

        age = datetime.now(timezone.utc) - self.updated_at
        return (
            self.status in IN_PROGRESS_STATUSES
            and age.total_seconds() > timeout_minutes * 60
        )

    def can_retry(self) -> bool:
        return self.status == "ROLLED_BACK"


@dataclass
class User:
    id: str
    email: str
    is_active: bool
    created_at: datetime


@dataclass
class AuditEvent:
    entity: str
    entity_id: str
    action: str
    from_status: Optional[str]
    to_status: Optional[str]
    actor_id: str
    metadata: Optional[dict]
    timestamp: datetime = field(default=None)  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.timestamp is None:
            self.timestamp = datetime.now(timezone.utc)


@dataclass
class DeploymentHistory:
    deployment: Deployment
    audit_logs: list[AuditEvent]

    def latest_event(self) -> Optional[AuditEvent]:
        return self.audit_logs[-1] if self.audit_logs else None
