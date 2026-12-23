from typing import TYPE_CHECKING

from todo_app.contexts.users.domain.entities import UserId
from todo_app.contexts.users.domain.exceptions import UserNotFoundError

if TYPE_CHECKING:
    from uuid import UUID

    from todo_app.contexts.users.domain.entities import User
    from todo_app.contexts.users.domain.repositories import UserRepository


async def get_user_or_raise(repository: UserRepository, user_id: UUID) -> User:
    """Load a user by its id, or raise the domain's not-found error."""
    user = await repository.get(UserId(user_id))
    if user is None:
        raise UserNotFoundError(user_id)
    return user
