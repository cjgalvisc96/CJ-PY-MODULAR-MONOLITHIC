"""Write use cases: one class per command, each with a single ``execute``."""

import logging
from typing import TYPE_CHECKING

from todo_app.contexts.shared.domain.value_objects import Email
from todo_app.contexts.users.application.dto import RegisterUserInput, UserOutput
from todo_app.contexts.users.application.lookup import get_user_or_raise
from todo_app.contexts.users.domain.entities import Role, User

if TYPE_CHECKING:
    from uuid import UUID

    from todo_app.contexts.shared.domain.events import EventPublisher
    from todo_app.contexts.users.domain.repositories import UserRepository
    from todo_app.contexts.users.domain.services import EmailUniquenessChecker


logger = logging.getLogger(__name__)


class RegisterUserCommand:
    def __init__(
        self,
        repository: UserRepository,
        uniqueness: EmailUniquenessChecker,
        publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._uniqueness = uniqueness
        self._publisher = publisher

    async def execute(self, data: RegisterUserInput) -> UserOutput:
        email = Email(data.email)
        await self._uniqueness.ensure_unique(email)
        user = User.register(
            email=email,
            full_name=data.full_name,
            role=Role.parse(data.role),
        )
        await self._repository.add(user)
        await self._publisher.publish_all(user.pull_events())
        logger.info("user.registered", extra={"user_id": str(user.id.value)})
        return UserOutput.from_entity(user)


class ChangeUserRoleCommand:
    def __init__(self, repository: UserRepository) -> None:
        self._repository = repository

    async def execute(self, user_id: UUID, role: str) -> UserOutput:
        user = await get_user_or_raise(self._repository, user_id)
        user.change_role(Role.parse(role))
        await self._repository.update(user)
        logger.info("user.role_changed", extra={"user_id": str(user_id), "role": role})
        return UserOutput.from_entity(user)
