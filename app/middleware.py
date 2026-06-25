"""HTTP middleware registered on the FastAPI app.

Middleware in FastAPI runs in REVERSE registration order — the last one
registered runs first (innermost). register_middleware() registers them so the
effective order is: CORS (outermost) -> TrustedHost -> logging -> request_id
(innermost), guaranteeing request_id is set before anything else runs.
"""

from datetime import datetime, timezone
from typing import Callable
from uuid import uuid4

import structlog
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware

logger = structlog.get_logger()


async def request_id_middleware(
    request: Request, call_next: Callable
) -> Response:
    request_id = str(uuid4())
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


async def logging_middleware(
    request: Request, call_next: Callable
) -> Response:
    start_time = datetime.now(timezone.utc)
    response = await call_next(request)
    duration_ms = (
        datetime.now(timezone.utc) - start_time
    ).total_seconds() * 1000
    logger.info(
        "request_completed",
        method=request.method,
        path=request.url.path,
        status_code=response.status_code,
        duration_ms=round(duration_ms, 2),
        request_id=getattr(request.state, "request_id", None),
    )
    return response


def register_middleware(app: FastAPI) -> None:
    # Registration order matters: last registered runs first.
    # CORS registered first => runs last (outermost), handling preflight
    # OPTIONS before anything else.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    # Tighten allow_origins in production to specific frontend domains.

    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["*"],
    )
    # Tighten allowed_hosts to specific domains in production.

    app.middleware("http")(logging_middleware)
    # request_id registered last => runs first (innermost), so request_id is
    # available to logging_middleware and every endpoint.
    app.middleware("http")(request_id_middleware)
