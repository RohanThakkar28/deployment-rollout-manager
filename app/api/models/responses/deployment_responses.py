from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DeploymentResponse(BaseModel):
    id: str
    application_id: str
    status: str
    version: str
    environment: str
    triggered_by: str
    rollback_version: str | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


class DeploymentListResponse(BaseModel):
    id: str
    application_id: str
    status: str
    version: str
    environment: str
    triggered_by: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
    # Lighter model for list views — error_message/rollback_version omitted.


class AuditEventResponse(BaseModel):
    entity: str
    entity_id: str
    action: str
    from_status: str | None
    to_status: str | None
    actor_id: str
    metadata: dict | None
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)


class DeploymentCreatedResponse(BaseModel):
    deployment_id: str
    status: str
    message: str = "Deployment queued successfully"
    # Returned on 202 Accepted — tells the client what ID to poll.
