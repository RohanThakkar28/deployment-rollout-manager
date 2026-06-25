"""Application entry point.

Wires lifespan, middleware, exception handlers, and routers together. No
business logic lives here.
"""

from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

from app.configurations.configuration_parser import get_settings

settings = get_settings()
logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # STARTUP
    logger.info(
        "starting_up",
        environment=settings.environment,
        version=settings.app_version,
    )
    # Recover deployments left in an in-progress state by a previous crash.
    try:
        from app.init.dicontainer import container

        await container.deployment_service.recover_stuck_deployments()
        logger.info("stuck_deployment_recovery_complete")
    except Exception as e:
        logger.error("stuck_deployment_recovery_failed", error=str(e))

    yield

    # SHUTDOWN
    logger.info("shutting_down")
    from app.data.database import engine

    await engine.dispose()
    logger.info("database_connections_closed")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Application Deployment Management Service",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)


def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    openapi_schema = get_openapi(
        title=settings.app_name,
        version=settings.app_version,
        description="Application Deployment Management Service",
        routes=app.routes,
    )
    openapi_schema["components"]["securitySchemes"] = {
        "HTTPBearer": {
            "type": "http",
            "scheme": "bearer",
        }
    }
    for path in openapi_schema["paths"].values():
        for method in path.values():
            method["security"] = [{"HTTPBearer": []}]
    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi

from app.middleware import register_middleware  # noqa: E402

register_middleware(app)

from app.exception.exception_handler import register_handlers  # noqa: E402

register_handlers(app)

from app.api.endpoints import (  # noqa: E402
    applications,
    auth,
    deployments,
    health,
)

app.include_router(auth.router, prefix="/api/v1")
app.include_router(applications.router, prefix="/api/v1")
app.include_router(deployments.router, prefix="/api/v1")
app.include_router(health.router, prefix="/api/v1")


@app.get("/")
async def root():
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "docs": "/docs",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
        log_level="info",
    )
