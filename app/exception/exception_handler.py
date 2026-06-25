"""HTTP mapping for all domain exceptions.

This is the ONLY file in the codebase that knows about HTTP status codes.
The service/domain layers raise framework-agnostic exceptions; this module
translates them into a consistent HTTP error envelope.
"""

from fastapi import FastAPI, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.exception.service_exception import (
    ApplicationDeletedException,
    ApplicationNameConflictException,
    ApplicationNotActiveException,
    ApplicationNotFoundException,
    ConcurrentDeploymentException,
    DeploymentNotFoundException,
    DeploymentNotRetryableException,
    IdempotencyConflictException,
    InvalidApplicationNameException,
    InvalidCredentialsException,
    InvalidEmailException,
    InvalidStateTransitionException,
    InvalidTokenException,
    InvalidVersionException,
    RollbackFailedException,
    TokenExpiredException,
    UnauthorizedException,
    UserAlreadyExistsException,
    UserNotFoundException,
    VersionAlreadyDeployedException,
    WeakPasswordException,
)


def error_response(
    status_code: int, message: str, error_code: str
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": error_code,
                "message": message,
            }
        },
    )


def register_handlers(app: FastAPI) -> None:
    # ----- Deployment exceptions -----
    @app.exception_handler(DeploymentNotFoundException)
    async def handle_deployment_not_found(
        request: Request, exc: DeploymentNotFoundException
    ) -> JSONResponse:
        return error_response(404, exc.message, "DEPLOYMENT_NOT_FOUND")

    @app.exception_handler(InvalidStateTransitionException)
    async def handle_invalid_state_transition(
        request: Request, exc: InvalidStateTransitionException
    ) -> JSONResponse:
        return error_response(409, exc.message, "INVALID_STATE_TRANSITION")

    @app.exception_handler(ConcurrentDeploymentException)
    async def handle_concurrent_deployment(
        request: Request, exc: ConcurrentDeploymentException
    ) -> JSONResponse:
        return error_response(409, exc.message, "CONCURRENT_DEPLOYMENT")

    @app.exception_handler(DeploymentNotRetryableException)
    async def handle_deployment_not_retryable(
        request: Request, exc: DeploymentNotRetryableException
    ) -> JSONResponse:
        return error_response(409, exc.message, "DEPLOYMENT_NOT_RETRYABLE")

    @app.exception_handler(InvalidVersionException)
    async def handle_invalid_version(
        request: Request, exc: InvalidVersionException
    ) -> JSONResponse:
        return error_response(422, exc.message, "INVALID_VERSION")

    @app.exception_handler(RollbackFailedException)
    async def handle_rollback_failed(
        request: Request, exc: RollbackFailedException
    ) -> JSONResponse:
        return error_response(500, exc.message, "ROLLBACK_FAILED")

    # ----- Application exceptions -----
    @app.exception_handler(ApplicationNotFoundException)
    async def handle_application_not_found(
        request: Request, exc: ApplicationNotFoundException
    ) -> JSONResponse:
        return error_response(404, exc.message, "APPLICATION_NOT_FOUND")

    @app.exception_handler(ApplicationNameConflictException)
    async def handle_application_name_conflict(
        request: Request, exc: ApplicationNameConflictException
    ) -> JSONResponse:
        return error_response(409, exc.message, "APPLICATION_NAME_CONFLICT")

    @app.exception_handler(ApplicationNotActiveException)
    async def handle_application_not_active(
        request: Request, exc: ApplicationNotActiveException
    ) -> JSONResponse:
        return error_response(409, exc.message, "APPLICATION_NOT_ACTIVE")

    @app.exception_handler(ApplicationDeletedException)
    async def handle_application_deleted(
        request: Request, exc: ApplicationDeletedException
    ) -> JSONResponse:
        return error_response(409, exc.message, "APPLICATION_DELETED")

    @app.exception_handler(InvalidApplicationNameException)
    async def handle_invalid_application_name(
        request: Request, exc: InvalidApplicationNameException
    ) -> JSONResponse:
        return error_response(422, exc.message, "INVALID_APPLICATION_NAME")

    @app.exception_handler(InvalidEmailException)
    async def handle_invalid_email(
        request: Request, exc: InvalidEmailException
    ) -> JSONResponse:
        return error_response(422, exc.message, "INVALID_EMAIL")

    @app.exception_handler(WeakPasswordException)
    async def handle_weak_password(
        request: Request, exc: WeakPasswordException
    ) -> JSONResponse:
        return error_response(422, exc.message, "WEAK_PASSWORD")

    # ----- Auth exceptions -----
    @app.exception_handler(InvalidCredentialsException)
    async def handle_invalid_credentials(
        request: Request, exc: InvalidCredentialsException
    ) -> JSONResponse:
        return error_response(401, exc.message, "INVALID_CREDENTIALS")

    @app.exception_handler(TokenExpiredException)
    async def handle_token_expired(
        request: Request, exc: TokenExpiredException
    ) -> JSONResponse:
        return error_response(401, exc.message, "TOKEN_EXPIRED")

    @app.exception_handler(InvalidTokenException)
    async def handle_invalid_token(
        request: Request, exc: InvalidTokenException
    ) -> JSONResponse:
        return error_response(401, exc.message, "INVALID_TOKEN")

    @app.exception_handler(UserNotFoundException)
    async def handle_user_not_found(
        request: Request, exc: UserNotFoundException
    ) -> JSONResponse:
        return error_response(404, exc.message, "USER_NOT_FOUND")

    @app.exception_handler(UserAlreadyExistsException)
    async def handle_user_already_exists(
        request: Request, exc: UserAlreadyExistsException
    ) -> JSONResponse:
        return error_response(409, exc.message, "USER_ALREADY_EXISTS")

    # ----- Idempotency exceptions -----
    @app.exception_handler(IdempotencyConflictException)
    async def handle_idempotency_conflict(
        request: Request, exc: IdempotencyConflictException
    ) -> JSONResponse:
        return error_response(409, exc.message, "IDEMPOTENCY_CONFLICT")

    # ----- Authorization -----
    @app.exception_handler(UnauthorizedException)
    async def handle_unauthorized(
        request: Request, exc: UnauthorizedException
    ) -> JSONResponse:
        return error_response(403, exc.message, "UNAUTHORIZED")

    @app.exception_handler(VersionAlreadyDeployedException)
    async def handle_version_already_deployed(
        request: Request, exc: VersionAlreadyDeployedException
    ) -> JSONResponse:
        return error_response(409, exc.message, "VERSION_ALREADY_DEPLOYED")

    # ----- FastAPI built-in exceptions -----
    @app.exception_handler(RequestValidationError)
    async def handle_request_validation(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "Request validation failed",
                    "details": jsonable_encoder(exc.errors()),
                }
            },
        )

    @app.exception_handler(HTTPException)
    async def handle_http_exception(
        request: Request, exc: HTTPException
    ) -> JSONResponse:
        return error_response(exc.status_code, str(exc.detail), "HTTP_ERROR")

    # ----- Catch-all -----
    @app.exception_handler(Exception)
    async def handle_unexpected(
        request: Request, exc: Exception
    ) -> JSONResponse:
        return error_response(
            500, "An unexpected error occurred", "INTERNAL_SERVER_ERROR"
        )
