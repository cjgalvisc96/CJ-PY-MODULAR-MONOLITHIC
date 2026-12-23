"""Task aggregate and its value objects — pure Python: no ORM, no framework."""

from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING

from todo_app.contexts.shared.domain.entities import AggregateRoot, EntityId
from todo_app.contexts.shared.domain.exceptions import DomainValidationError
from todo_app.contexts.tasks.domain.events import TaskCompleted, TaskCreated
from todo_app.contexts.tasks.domain.exceptions import EmptyTaskTitleError

if TYPE_CHECKING:
    from datetime import date


class TaskId(EntityId):
    """Identity of a Task aggregate."""


class TaskStatus(StrEnum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"

    @classmethod
    def parse(cls, raw: str) -> TaskStatus:
        try:
            return cls(str(raw).lower())
        except ValueError as exc:
            raise DomainValidationError(f"Unknown task status: {raw!r}") from exc


class OwnerId(EntityId):
    """Opaque reference to the owning user (a UserId from the users context)."""


@dataclass(eq=False)
class Task(AggregateRoot):
    """Aggregate root; the owner is an opaque id, not a User, to preserve isolation."""

    id: TaskId
    owner_id: OwnerId
    title: str
    description: str = ""
    status: TaskStatus = TaskStatus.PENDING
    due_date: date | None = None

    def __post_init__(self) -> None:
        super().__init__()
        if not self.title.strip():
            raise EmptyTaskTitleError()
        self.title = self.title.strip()

    @classmethod
    def create(
        cls,
        *,
        owner_id: OwnerId,
        title: str,
        description: str = "",
        due_date: date | None = None,
        task_id: TaskId | None = None,
    ) -> Task:
        task = cls(
            id=task_id or TaskId.generate(),
            owner_id=owner_id,
            title=title,
            description=description,
            due_date=due_date,
        )
        task.record_event(
            TaskCreated(
                task_id=task.id.value,
                owner_id=owner_id.value,
                title=task.title,
            )
        )
        return task

    def complete(self) -> None:
        if self.status is TaskStatus.COMPLETED:
            return
        self.status = TaskStatus.COMPLETED
        self.record_event(TaskCompleted(task_id=self.id.value))

    def start(self) -> None:
        if self.status is TaskStatus.COMPLETED:
            raise DomainValidationError("Cannot start a completed task")
        self.status = TaskStatus.IN_PROGRESS

    def update_details(
        self,
        *,
        title: str | None = None,
        description: str | None = None,
        due_date: date | None = None,
    ) -> None:
        if title is not None:
            if not title.strip():
                raise EmptyTaskTitleError()
            self.title = title.strip()
        if description is not None:
            self.description = description
        if due_date is not None:
            self.due_date = due_date
