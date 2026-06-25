import re

from app.core.constants import VALID_TRANSITIONS
from app.domain.entities import Application, Deployment
from app.exception.service_exception import (
    ApplicationDeletedException,
    ApplicationNotActiveException,
    ConcurrentDeploymentException,
    DeploymentNotRetryableException,
    InvalidApplicationNameException,
    InvalidStateTransitionException,
    InvalidVersionException,
    VersionAlreadyDeployedException,
)


class DeploymentRules:
    @staticmethod
    def validate_transition(current: str, next_status: str) -> None:
        allowed = VALID_TRANSITIONS.get(current, [])
        if next_status not in allowed:
            raise InvalidStateTransitionException(current, next_status)

    @staticmethod
    def validate_retry(deployment: Deployment) -> None:
        if not deployment.can_retry():
            raise DeploymentNotRetryableException(
                deployment.id, deployment.status
            )

    @staticmethod
    def validate_no_active_deployment(
        active_count: int, application_id: str
    ) -> None:
        if active_count > 0:
            raise ConcurrentDeploymentException(application_id)

    @staticmethod
    def validate_application_active(application: Application) -> None:
        if not application.is_active():
            raise ApplicationNotActiveException(application.id)

    @staticmethod
    def validate_version(version: str) -> None:
        if not version or not version.strip():
            raise InvalidVersionException(version)
        if not re.match(r"^[a-zA-Z0-9.\-]+$", version):
            raise InvalidVersionException(version)

    @staticmethod
    def validate_version_not_deployed(
        version: str, latest_deployed: Deployment | None
    ) -> None:
        if latest_deployed is None:
            return  # no previous deployment, proceed
        if latest_deployed.version == version:
            raise VersionAlreadyDeployedException(
                version=version,
                application_id=latest_deployed.application_id,
            )


class ApplicationRules:
    @staticmethod
    def validate_name(name: str) -> None:
        if not name or not name.strip():
            raise InvalidApplicationNameException(name)
        if not (3 <= len(name) <= 50):
            raise InvalidApplicationNameException(name)
        if not re.match(r"^[a-z0-9\-]+$", name):
            raise InvalidApplicationNameException(name)

    @staticmethod
    def validate_not_deleted(application: Application) -> None:
        if application.deleted_at is not None:
            raise ApplicationDeletedException(application.id)
