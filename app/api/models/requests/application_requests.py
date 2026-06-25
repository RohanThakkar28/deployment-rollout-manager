from pydantic import BaseModel, Field, model_validator


class ApplicationCreateRequest(BaseModel):
    name: str = Field(
        ...,
        min_length=3,
        max_length=50,
        description="Lowercase letters, numbers, hyphens only",
        examples=["payments-service"],
    )
    description: str | None = Field(
        default=None,
        max_length=500,
        description="Optional description",
    )


class ApplicationUpdateRequest(BaseModel):
    name: str | None = Field(
        default=None,
        min_length=3,
        max_length=50,
        description="Lowercase letters, numbers, hyphens only",
    )
    description: str | None = Field(
        default=None,
        max_length=500,
    )

    @model_validator(mode="after")
    def at_least_one_field(self) -> "ApplicationUpdateRequest":
        if self.name is None and self.description is None:
            raise ValueError(
                "At least one field must be provided for update"
            )
        return self
