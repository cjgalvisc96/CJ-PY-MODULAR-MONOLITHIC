"""Contract of the users context — everything another context may know about it.

Like a ``.proto`` file: the messages that cross the boundary and the operations
on offer. The users context implements it; consumers depend on this module only,
never on ``contexts.users``.
"""

from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from uuid import UUID


@dataclass(frozen=True, slots=True)
class UserSummary:
    """Message: the public view of a user."""

    id: UUID
    full_name: str
    is_active: bool


@dataclass(frozen=True, slots=True)
class Principal:
    """Message: who is making a request, as their access token says."""

    user_id: UUID
    roles: frozenset[str]


class UserService(Protocol):
    """Service: what other contexts may ask the users context."""

    async def get_user(self, user_id: UUID) -> UserSummary | None:
        """Return the user with that id, or ``None`` when there is none."""
        ...


class AuthService(Protocol):
    """Service: who is calling."""

    async def authenticate(self, token: str) -> Principal:
        """Who the access token belongs to; raise ``AuthenticationError`` when it is not valid."""
        ...
