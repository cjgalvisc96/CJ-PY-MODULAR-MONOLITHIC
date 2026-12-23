"""Contract of the tasks context — everything another context may know about it.

The tasks context implements it; consumers depend on this module only, never on
``contexts.tasks``.
"""

from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from uuid import UUID


@dataclass(frozen=True, slots=True)
class TaskSummary:
    """Message: the public view of a task."""

    title: str
    status: str


class TaskService(Protocol):
    """Service: what other contexts may ask the tasks context."""

    async def list_tasks_for_owner(self, owner_id: UUID, *, limit: int = 20) -> list[TaskSummary]:
        """Return the owner's tasks, at most ``limit`` of them."""
        ...
