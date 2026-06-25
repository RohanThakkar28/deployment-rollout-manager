"""Application CRUD HTTP routes.

Only routing, delegation to ApplicationService, and response shaping — no
business logic. current_user.email is passed as the actor (created_by /
updated_by / deleted_by) so audit logs are human-readable.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.models.common import (
    APIResponse,
    PaginatedResponse,
    SuccessResponse,
)
from app.api.models.requests.application_requests import (
    ApplicationCreateRequest,
    ApplicationUpdateRequest,
)
from app.api.models.responses.application_responses import (
    ApplicationListResponse,
    ApplicationResponse,
)
from app.api.models.responses.deployment_responses import (
    DeploymentListResponse,
)
from app.core.pagination import PaginationParams, get_pagination
from app.core.security import get_current_user
from app.data.database import get_db
from app.domain.entities import User
from app.service.application_service import ApplicationService

router = APIRouter(prefix="/applications", tags=["Applications"])


def get_application_service() -> ApplicationService:
    from app.init.dicontainer import container

    return container.application_service


@router.post(
    "",
    response_model=APIResponse[ApplicationResponse],
    status_code=201,
)
async def create_application(
    request: ApplicationCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: ApplicationService = Depends(get_application_service),
) -> APIResponse[ApplicationResponse]:
    application = await service.create(
        db,
        name=request.name,
        description=request.description,
        created_by=current_user.email,
    )
    return APIResponse.created(
        data=ApplicationResponse.model_validate(
            application, from_attributes=True
        ),
        message="Application registered successfully",
    )


@router.get(
    "",
    response_model=APIResponse[
        PaginatedResponse[ApplicationListResponse]
    ],
)
async def list_applications(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    pagination: PaginationParams = Depends(get_pagination),
    service: ApplicationService = Depends(get_application_service),
) -> APIResponse[PaginatedResponse[ApplicationListResponse]]:
    result = await service.list_all(db, pagination)
    return APIResponse.ok(
        data=PaginatedResponse.from_paged_result(
            result, ApplicationListResponse
        )
    )


@router.get(
    "/{application_id}",
    response_model=APIResponse[ApplicationResponse],
)
async def get_application(
    application_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: ApplicationService = Depends(get_application_service),
) -> APIResponse[ApplicationResponse]:
    application = await service.get_by_id(
        db, application_id, current_user.email
    )
    return APIResponse.ok(
        data=ApplicationResponse.model_validate(
            application, from_attributes=True
        )
    )


@router.patch(
    "/{application_id}",
    response_model=APIResponse[ApplicationResponse],
)
async def update_application(
    application_id: str,
    request: ApplicationUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: ApplicationService = Depends(get_application_service),
) -> APIResponse[ApplicationResponse]:
    application = await service.update(
        db,
        application_id=application_id,
        name=request.name,
        description=request.description,
        updated_by=current_user.email,
    )
    return APIResponse.ok(
        data=ApplicationResponse.model_validate(
            application, from_attributes=True
        ),
        message="Application updated successfully",
    )


@router.delete(
    "/{application_id}",
    response_model=SuccessResponse,
)
async def delete_application(
    application_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: ApplicationService = Depends(get_application_service),
) -> SuccessResponse:
    await service.delete(
        db,
        application_id=application_id,
        deleted_by=current_user.email,
    )
    return SuccessResponse(message="Application deleted successfully")


@router.get(
    "/{application_id}/deployments",
    response_model=APIResponse[
        PaginatedResponse[DeploymentListResponse]
    ],
)
async def get_application_deployments(
    application_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    pagination: PaginationParams = Depends(get_pagination),
    service: ApplicationService = Depends(get_application_service),
) -> APIResponse[PaginatedResponse[DeploymentListResponse]]:
    result = await service.get_deployment_history(
        db, application_id, pagination, current_user.email
    )
    return APIResponse.ok(
        data=PaginatedResponse.from_paged_result(
            result, DeploymentListResponse
        )
    )
