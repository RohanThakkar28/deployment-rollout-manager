from pydantic import BaseModel, Field, field_validator

from app.core.constants import Environment


class DeploymentCreateRequest(BaseModel):
    application_id: str = Field(
        ...,
        description="ID of the application to deploy",
        examples=["abc123def456"],
    )
    version: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Version to deploy e.g. 1.0.0 or abc123",
        examples=["1.0.0", "2.1.0-hotfix"],
    )
    environment: str = Field(
        default="production",
        description="Target environment",
        examples=["production", "staging", "development"],
    )

    @field_validator("environment")
    @classmethod
    def validate_environment(cls, v: str) -> str:
        allowed = [e.value for e in Environment]
        if v not in allowed:
            raise ValueError(f"environment must be one of {allowed}")
        return v


class DeploymentRetryRequest(BaseModel):
    pass
    # No body needed — deployment_id comes from path param.
    # Empty model keeps the endpoint pattern consistent.
