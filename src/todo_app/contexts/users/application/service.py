"""The users context's side of its contract (``contexts/shared/contracts/users.py``)."""

from typing import TYPE_CHECKING

from todo_app.contexts.shared.contracts.users import UserService, UserSummary
from todo_app.contexts.users.domain.entities import UserId

if TYPE_CHECKING:
    from uuid import UUID

    from todo_app.contexts.users.domain.repositories import UserRepository


class UserContractService(UserService):
    def __init__(self, repository: UserRepository) -> None:
        self._repository = repository

    async def get_user(self, user_id: UUID) -> UserSummary | None:
        user = await self._repository.get(UserId(user_id))
        if user is None:
            return None
        return UserSummary(id=user.id.value, full_name=user.full_name, is_active=user.is_active)
