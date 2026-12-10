import logging
from typing import TYPE_CHECKING

from todo_app.contexts.users.application.dto.user_dto import UserOutput
from todo_app.contexts.users.domain.exceptions import UserNotFoundError
from todo_app.contexts.users.domain.value_objects.role import Role
from todo_app.contexts.users.domain.value_objects.user_id import UserId

if TYPE_CHECKING:
    from uuid import UUID

    from todo_app.contexts.users.domain.repositories.user_repository import UserRepository

logger = logging.getLogger(__name__)


class ChangeUserRoleCommand:
    def __init__(self, repository: UserRepository) -> None:
        self._repository = repository

    async def execute(self, user_id: UUID, role: str) -> UserOutput:
        user = await self._repository.get(UserId(user_id))
        if user is None:
            raise UserNotFoundError(user_id)
        user.change_role(Role.parse(role))
        await self._repository.update(user)
        logger.info("user.role_changed", extra={"user_id": str(user_id), "role": role})
        return UserOutput.from_entity(user)
