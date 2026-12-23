"""Read use cases: one class per query, each with a single ``execute``."""

from typing import TYPE_CHECKING

from todo_app.contexts.shared.application.pagination import Page
from todo_app.contexts.users.application.dto import UserOutput
from todo_app.contexts.users.application.lookup import get_user_or_raise

if TYPE_CHECKING:
    from uuid import UUID

    from todo_app.contexts.users.domain.repositories import UserRepository


class GetUserByIdQuery:
    def __init__(self, repository: UserRepository) -> None:
        self._repository = repository

    async def execute(self, user_id: UUID) -> UserOutput:
        user = await get_user_or_raise(self._repository, user_id)
        return UserOutput.from_entity(user)


class ListUsersQuery:
    def __init__(self, repository: UserRepository) -> None:
        self._repository = repository

    async def execute(self, *, limit: int = 50, offset: int = 0) -> Page[UserOutput]:
        users = await self._repository.list(limit=limit, offset=offset)
        total = await self._repository.count()
        items = [UserOutput.from_entity(u) for u in users]
        return Page(items=items, total=total, limit=limit, offset=offset)
