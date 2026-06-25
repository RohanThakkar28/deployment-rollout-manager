"""Authentication HTTP routes.

This layer only handles HTTP: extract request data, delegate to AuthService,
return a response. No business logic, no DB queries, no token manipulation.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.models.common import APIResponse, SuccessResponse
from app.api.models.requests.auth_requests import (
    LoginRequest,
    RefreshTokenRequest,
    RegisterRequest,
)
from app.api.models.responses.auth_responses import (
    AccessTokenResponse,
    TokenResponse,
    UserResponse,
)
from app.core.security import get_current_user, oauth2_scheme
from app.data.database import get_db
from app.domain.entities import User
from app.service.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


def get_auth_service() -> AuthService:
    from app.init.dicontainer import container

    return container.auth_service


@router.post(
    "/register",
    response_model=APIResponse[UserResponse],
    status_code=201,
)
async def register(
    request: RegisterRequest,
    db: AsyncSession = Depends(get_db),
    auth_service: AuthService = Depends(get_auth_service),
) -> APIResponse[UserResponse]:
    user = await auth_service.register(
        db, email=request.email, password=request.password
    )
    return APIResponse.created(
        data=UserResponse.model_validate(user, from_attributes=True),
        message="User registered successfully",
    )


@router.post("/login", response_model=APIResponse[TokenResponse])
async def login(
    request: LoginRequest,
    db: AsyncSession = Depends(get_db),
    auth_service: AuthService = Depends(get_auth_service),
) -> APIResponse[TokenResponse]:
    tokens = await auth_service.login(
        db, email=request.email, password=request.password
    )
    return APIResponse.ok(
        data=TokenResponse(**tokens),
        message="Login successful",
    )


@router.post("/refresh", response_model=APIResponse[AccessTokenResponse])
async def refresh(
    request: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db),
    auth_service: AuthService = Depends(get_auth_service),
) -> APIResponse[AccessTokenResponse]:
    result = await auth_service.refresh(
        db, refresh_token=request.refresh_token
    )
    return APIResponse.ok(data=AccessTokenResponse(**result))


@router.post("/logout", response_model=SuccessResponse)
async def logout(
    current_user: User = Depends(get_current_user),
    auth_service: AuthService = Depends(get_auth_service),
    token: str = Depends(oauth2_scheme),
) -> SuccessResponse:
    await auth_service.logout(token)
    return SuccessResponse(message="Logged out successfully")


@router.get("/me", response_model=APIResponse[UserResponse])
async def get_me(
    current_user: User = Depends(get_current_user),
) -> APIResponse[UserResponse]:
    return APIResponse.ok(
        data=UserResponse.model_validate(
            current_user, from_attributes=True
        )
    )
