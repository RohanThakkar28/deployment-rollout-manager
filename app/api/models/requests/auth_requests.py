from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    email: str = Field(
        ...,
        description="Valid email address",
        examples=["user@example.com"],
    )
    password: str = Field(
        ...,
        min_length=8,
        description="Minimum 8 characters",
        examples=["securepass123"],
    )


class LoginRequest(BaseModel):
    email: str
    password: str


class RefreshTokenRequest(BaseModel):
    refresh_token: str = Field(
        ...,
        description="Valid refresh token",
    )
