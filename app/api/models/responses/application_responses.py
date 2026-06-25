from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ApplicationResponse(BaseModel):
    id: str
    name: str
    description: str | None
    status: str
    created_by: str
    created_at: datetime
    updated_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


class ApplicationListResponse(BaseModel):
    id: str
    name: str
    status: str
    created_by: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
    # Lighter model for list views — description omitted to reduce payload.
