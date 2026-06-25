from enum import Enum


class DeploymentStatus(str, Enum):
    PENDING = "PENDING"
    DEPLOYING = "DEPLOYING"
    DEPLOYED = "DEPLOYED"
    ROLLING_BACK = "ROLLING_BACK"
    ROLLED_BACK = "ROLLED_BACK"
    FAILED = "FAILED"


class ApplicationStatus(str, Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"


class Environment(str, Enum):
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


VALID_TRANSITIONS: dict[DeploymentStatus, list[DeploymentStatus]] = {
    DeploymentStatus.PENDING: [DeploymentStatus.DEPLOYING],
    DeploymentStatus.DEPLOYING: [
        DeploymentStatus.DEPLOYED,
        DeploymentStatus.ROLLING_BACK,
    ],
    DeploymentStatus.ROLLING_BACK: [DeploymentStatus.ROLLED_BACK],
    DeploymentStatus.ROLLED_BACK: [DeploymentStatus.PENDING],
    DeploymentStatus.DEPLOYED: [],
    DeploymentStatus.FAILED: [],
}

TERMINAL_STATUSES: set[DeploymentStatus] = {
    DeploymentStatus.DEPLOYED,
    DeploymentStatus.ROLLED_BACK,
    DeploymentStatus.FAILED,
}

IN_PROGRESS_STATUSES: set[DeploymentStatus] = {
    DeploymentStatus.DEPLOYING,
    DeploymentStatus.ROLLING_BACK,
}

STUCK_TIMEOUT_MINUTES = 30

DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100

IDEMPOTENCY_KEY_EXPIRE_HOURS = 24
