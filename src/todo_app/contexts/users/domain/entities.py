"""User aggregate and its value objects — pure Python: no ORM, no framework."""

from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING

from todo_app.contexts.shared.domain.entities import AggregateRoot, EntityId
from todo_app.contexts.shared.domain.exceptions import DomainValidationError
from todo_app.contexts.users.domain.events import UserRegistered

if TYPE_CHECKING:
    from todo_app.contexts.shared.domain.value_objects import Email


class UserId(EntityId):
    """Identity of a User aggregate."""


class Role(StrEnum):
    """Authorization role — mirrors the Keycloak realm role."""

    ADMIN = "admin"
    MEMBER = "member"

    @classmethod
    def parse(cls, raw: str) -> Role:
        try:
            return cls(str(raw).lower())
        except ValueError as exc:
            raise DomainValidationError(f"Unknown role: {raw!r}") from exc

    @property
    def is_admin(self) -> bool:
        return self is Role.ADMIN


@dataclass(eq=False)
class User(AggregateRoot):
    id: UserId
    email: Email
    full_name: str
    role: Role = Role.MEMBER
    is_active: bool = True

    def __post_init__(self) -> None:
        super().__init__()
        if not self.full_name.strip():
            raise DomainValidationError("User full_name must not be empty")

    @classmethod
    def register(
        cls,
        *,
        email: Email,
        full_name: str,
        role: Role = Role.MEMBER,
        user_id: UserId | None = None,
    ) -> User:
        user = cls(
            id=user_id or UserId.generate(),
            email=email,
            full_name=full_name.strip(),
            role=role,
        )
        user.record_event(
            UserRegistered(
                user_id=user.id.value,
                email=str(email),
            )
        )
        return user

    def rename(self, full_name: str) -> None:
        if not full_name.strip():
            raise DomainValidationError("User full_name must not be empty")
        self.full_name = full_name.strip()

    def change_role(self, role: Role) -> None:
        self.role = role

    def deactivate(self) -> None:
        self.is_active = False
