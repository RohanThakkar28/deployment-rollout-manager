"""Dependency injection container — the single place where concrete classes are
instantiated and wired together.

Wiring order matters:
1. DAOs have no dependencies — create first
2. Services depend on DAOs — create second
3. Same DAO instance is passed to multiple services — not separate instances

__init__ parameter order per service:
  AuthService:        (user_dao)
  ApplicationService: (application_dao, audit_dao, deployment_dao)
  DeploymentService:  (deployment_dao, application_dao, audit_dao,
                       idempotency_dao)

DAOs are stateless (db is passed per method call, never stored), so one
instance each is safe to share across all services and concurrent requests.
"""

from app.data.dao.application_dao import ApplicationDAO
from app.data.dao.audit_dao import AuditDAO
from app.data.dao.deployment_dao import DeploymentDAO
from app.data.dao.idempotency_dao import IdempotencyDAO
from app.data.dao.user_dao import UserDAO
from app.service.application_service import ApplicationService
from app.service.auth_service import AuthService
from app.service.deployment_service import DeploymentService


class Container:
    def __init__(self) -> None:
        # DAOs first — no dependencies.
        self.user_dao = UserDAO()
        self.application_dao = ApplicationDAO()
        self.deployment_dao = DeploymentDAO()
        self.audit_dao = AuditDAO()
        self.idempotency_dao = IdempotencyDAO()

        # Services next — depend on DAOs.
        self.auth_service = AuthService(
            user_dao=self.user_dao,
        )

        self.application_service = ApplicationService(
            application_dao=self.application_dao,
            audit_dao=self.audit_dao,
            deployment_dao=self.deployment_dao,
        )

        self.deployment_service = DeploymentService(
            deployment_dao=self.deployment_dao,
            application_dao=self.application_dao,
            audit_dao=self.audit_dao,
            idempotency_dao=self.idempotency_dao,
        )


# Single global instance — created once at import time, shared everywhere.
container = Container()
