"""Base classes for aggregates and their identities — pure Python."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, Self
from uuid import UUID, uuid7

from todo_app.contexts.shared.domain.exceptions import DomainValidationError

if TYPE_CHECKING:
    from todo_app.contexts.shared.domain.events import DomainEvent


@dataclass(frozen=True, slots=True)
class EntityId:
    """An immutable UUID identity. Subclass per aggregate for type safety.

    The UUID is a version 7, which grows with time: rows created at the same instant keep
    their order.
    """

    value: UUID

    def __post_init__(self) -> None:
        if not isinstance(self.value, UUID):
            raise DomainValidationError(f"{type(self).__name__} must wrap a UUID")

    @classmethod
    def generate(cls) -> Self:
        return cls(uuid7())

    @classmethod
    def from_string(cls, raw: str) -> Self:
        try:
            return cls(UUID(str(raw)))
        except (ValueError, AttributeError, TypeError) as exc:
            raise DomainValidationError(f"Invalid {cls.__name__}: {raw!r}") from exc

    def __str__(self) -> str:
        return str(self.value)


class AggregateRoot:
    """Base for aggregate roots; records domain events for later publication."""

    def __init__(self) -> None:
        self._events: list[DomainEvent] = []

    def record_event(self, event: DomainEvent) -> None:
        self._events.append(event)

    def pull_events(self) -> list[DomainEvent]:
        events = list(self._events)
        self._events.clear()
        return events
