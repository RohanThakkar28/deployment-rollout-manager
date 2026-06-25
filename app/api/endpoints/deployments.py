"""Deployment HTTP routes: async 202 create, polling, audit trail, retry.

create/retry return 202 (accepted, not complete) and register a background task
AFTER the DB commit, so the deployment row is guaranteed to exist before the
worker runs. Clients poll GET /{deployment_id} to track progress.
"""

from fastapi import APIRouter, BackgroundTasks, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.models.common import APIResponse, PaginatedResponse
from app.api.models.requests.deployment_requests import (
    DeploymentCreateRequest,
)
from app.api.models.responses.deployment_responses import (
    AuditEventResponse,
    DeploymentCreatedResponse,
    DeploymentListResponse,
    DeploymentResponse,
)
from app.core.pagination import PaginationParams, get_pagination
from app.core.security import get_current_user
from app.data.database import get_db
from app.domain.entities import User
from app.service.deployment_service import DeploymentService

router = APIRouter(prefix="/deployments", tags=["Deployments"])


def get_deployment_service() -> DeploymentService:
    from app.init.dicontainer import container

    return container.deployment_service


@router.post(
    "",
    response_model=APIResponse[DeploymentCreatedResponse],
    status_code=202,
)
async def create_deployment(
    request: DeploymentCreateRequest,
    http_request: Request,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: DeploymentService = Depends(get_deployment_service),
) -> APIResponse[DeploymentCreatedResponse]:
    idempotency_key = http_request.headers.get("Idempotency-Key")

    deployment = await service.create_pending(
        db,
        application_id=request.application_id,
        version=request.version,
        environment=request.environment,
        triggered_by=current_user.email,
        idempotency_key=idempotency_key,
        current_user_email=current_user.email,
    )
    background_tasks.add_task(
        service.process_deployment, deployment.id
    )
    return APIResponse.ok(
        data=DeploymentCreatedResponse(
            deployment_id=deployment.id,
            status=deployment.status,
            message="Deployment queued successfully",
        )
    )


@router.get(
    "/{deployment_id}",
    response_model=APIResponse[DeploymentResponse],
)
async def get_deployment(
    deployment_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: DeploymentService = Depends(get_deployment_service),
) -> APIResponse[DeploymentResponse]:
    deployment = await service.get_by_id(
        db, deployment_id, current_user.email
    )
    return APIResponse.ok(
        data=DeploymentResponse.model_validate(
            deployment, from_attributes=True
        )
    )


@router.get(
    "",
    response_model=APIResponse[
        PaginatedResponse[DeploymentListResponse]
    ],
)
async def list_deployments(
    application_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    pagination: PaginationParams = Depends(get_pagination),
    service: DeploymentService = Depends(get_deployment_service),
) -> APIResponse[PaginatedResponse[DeploymentListResponse]]:
    result = await service.list_by_application(
        db, application_id, pagination, current_user.email
    )
    return APIResponse.ok(
        data=PaginatedResponse.from_paged_result(
            result, DeploymentListResponse
        )
    )


@router.get(
    "/{deployment_id}/audit",
    response_model=APIResponse[PaginatedResponse[AuditEventResponse]],
)
async def get_deployment_audit(
    deployment_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    pagination: PaginationParams = Depends(get_pagination),
    service: DeploymentService = Depends(get_deployment_service),
) -> APIResponse[PaginatedResponse[AuditEventResponse]]:
    result = await service.get_audit_log(
        db, deployment_id, pagination, current_user.email
    )
    return APIResponse.ok(
        data=PaginatedResponse.from_paged_result(
            result, AuditEventResponse
        )
    )


@router.post(
    "/{deployment_id}/retry",
    response_model=APIResponse[DeploymentResponse],
    status_code=202,
)
async def retry_deployment(
    deployment_id: str,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    service: DeploymentService = Depends(get_deployment_service),
) -> APIResponse[DeploymentResponse]:
    deployment = await service.retry(
        db,
        deployment_id=deployment_id,
        triggered_by=current_user.email,
    )
    background_tasks.add_task(
        service.process_deployment, deployment.id
    )
    return APIResponse.ok(
        data=DeploymentResponse.model_validate(
            deployment, from_attributes=True
        ),
        message="Deployment retry queued successfully",
    )
