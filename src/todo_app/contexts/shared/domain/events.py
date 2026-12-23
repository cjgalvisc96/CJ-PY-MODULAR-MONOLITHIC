"""Domain events and the port that publishes them."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Protocol
from uuid import UUID, uuid4


@dataclass(frozen=True, kw_only=True)
class DomainEvent:
    """A fact that happened in the domain; subclasses add their own payload fields."""

    event_id: UUID = field(default_factory=uuid4)
    occurred_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    @property
    def name(self) -> str:
        return type(self).__name__


class EventPublisher(Protocol):
    """Port: publishes domain events to whoever subscribed."""

    async def publish_all(self, events: list[DomainEvent]) -> None: ...
