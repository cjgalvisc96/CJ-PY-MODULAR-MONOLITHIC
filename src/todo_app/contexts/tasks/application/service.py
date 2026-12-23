"""The tasks context's side of its contract (``contexts/shared/contracts/tasks.py``)."""

from typing import TYPE_CHECKING

from todo_app.contexts.shared.contracts.tasks import TaskService, TaskSummary
from todo_app.contexts.tasks.domain.entities import OwnerId

if TYPE_CHECKING:
    from uuid import UUID

    from todo_app.contexts.tasks.domain.repositories import TaskRepository


class TaskContractService(TaskService):
    def __init__(self, repository: TaskRepository) -> None:
        self._repository = repository

    async def list_tasks_for_owner(self, owner_id: UUID, *, limit: int = 20) -> list[TaskSummary]:
        tasks = await self._repository.list(owner_id=OwnerId(owner_id), limit=limit)
        return [TaskSummary(title=task.title, status=task.status.value) for task in tasks]
