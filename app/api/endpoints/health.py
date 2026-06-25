"""Liveness and readiness endpoints. No auth — these must be publicly
reachable by load balancers and orchestration platforms.

GET /health      -> default health check (process alive)
GET /health/live -> liveness (process alive; never fails)
GET /health/ready -> readiness (real DB connectivity via SELECT 1)
"""

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.models.common import HealthResponse
from app.configurations.configuration_parser import get_settings
from app.data.database import get_db

settings = get_settings()

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("/live", response_model=HealthResponse)
async def liveness() -> HealthResponse:
    return HealthResponse(
        status="ok",
        environment=settings.environment,
        version=settings.app_version,
    )


@router.get("/ready", response_model=HealthResponse)
async def readiness(db: AsyncSession = Depends(get_db)):
    try:
        await db.execute(text("SELECT 1"))
        return HealthResponse(
            status="ok",
            environment=settings.environment,
            version=settings.app_version,
            db="connected",
        )
    except Exception:
        return JSONResponse(
            status_code=503,
            content={
                "status": "error",
                "environment": settings.environment,
                "version": settings.app_version,
                "db": "disconnected",
            },
        )


@router.get("", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        environment=settings.environment,
        version=settings.app_version,
    )
