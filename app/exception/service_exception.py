"""Custom domain exceptions.

Zero imports from FastAPI. No HTTP status codes anywhere in this file.
The exception handler is the only place that maps these to HTTP responses.
"""


class AppException(Exception):
    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


class DeploymentNotFoundException(AppException):
    def __init__(self, deployment_id: str):
        self.deployment_id = deployment_id
        super().__init__(f"Deployment {deployment_id} not found")


class InvalidStateTransitionException(AppException):
    def __init__(self, current: str, next_status: str):
        self.current = current
        self.next_status = next_status
        super().__init__(
            f"Cannot transition from {current} to {next_status}"
        )


class ConcurrentDeploymentException(AppException):
    def __init__(self, application_id: str):
        self.application_id = application_id
        super().__init__(
            f"Application {application_id} already has "
            f"an active deployment in progress"
        )


class DeploymentNotRetryableException(AppException):
    def __init__(self, deployment_id: str, current_status: str):
        self.deployment_id = deployment_id
        self.current_status = current_status
        super().__init__(
            f"Deployment {deployment_id} cannot be retried "
            f"from status {current_status}. "
            f"Only ROLLED_BACK deployments can be retried."
        )


class InvalidVersionException(AppException):
    def __init__(self, version: str):
        self.version = version
        super().__init__(
            f"Invalid version format: {version}. "
            f"Only letters, numbers, dots and hyphens allowed."
        )


class RollbackFailedException(AppException):
    def __init__(self, deployment_id: str, reason: str):
        self.deployment_id = deployment_id
        self.reason = reason
        super().__init__(
            f"Rollback failed for deployment {deployment_id}: {reason}"
        )


class ApplicationNotFoundException(AppException):
    def __init__(self, application_id: str):
        self.application_id = application_id
        super().__init__(f"Application {application_id} not found")


class ApplicationNameConflictException(AppException):
    def __init__(self, name: str):
        self.name = name
        super().__init__(
            f"Application with name '{name}' already exists"
        )


class ApplicationNotActiveException(AppException):
    def __init__(self, application_id: str):
        self.application_id = application_id
        super().__init__(f"Application {application_id} is not active")


class ApplicationDeletedException(AppException):
    def __init__(self, application_id: str):
        self.application_id = application_id
        super().__init__(f"Application {application_id} has been deleted")


class InvalidApplicationNameException(AppException):
    def __init__(self, name: str):
        self.name = name
        super().__init__(
            f"Invalid application name: '{name}'. "
            f"Only lowercase letters, numbers and hyphens allowed. "
            f"Must be between 3 and 50 characters."
        )


class InvalidCredentialsException(AppException):
    def __init__(self):
        super().__init__("Invalid email or password")


class TokenExpiredException(AppException):
    def __init__(self):
        super().__init__("Token has expired")


class InvalidTokenException(AppException):
    def __init__(self):
        super().__init__("Invalid token")


class UserNotFoundException(AppException):
    def __init__(self, user_id: str):
        self.user_id = user_id
        super().__init__(f"User {user_id} not found")


class UserAlreadyExistsException(AppException):
    def __init__(self, email: str):
        self.email = email
        super().__init__(
            f"User with email '{email}' already exists"
        )


class InvalidEmailException(AppException):
    def __init__(self, email: str):
        self.email = email
        super().__init__(f"Invalid email format: {email}")


class WeakPasswordException(AppException):
    def __init__(self):
        super().__init__("Password must be at least 8 characters")


class UnauthorizedException(AppException):
    def __init__(self, resource_id: str):
        self.resource_id = resource_id
        super().__init__(
            f"You are not authorized to access resource {resource_id}"
        )


class VersionAlreadyDeployedException(AppException):
    def __init__(self, version: str, application_id: str):
        self.version = version
        self.application_id = application_id
        super().__init__(
            f"Version {version} is already deployed "
            f"for application {application_id}"
        )


class IdempotencyConflictException(AppException):
    def __init__(self, key: str):
        self.key = key
        super().__init__(
            f"Request with idempotency key '{key}' already processed"
        )
