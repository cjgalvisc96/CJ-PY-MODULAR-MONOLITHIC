from typing import TYPE_CHECKING

from todo_app.contexts.tasks.domain.entities import TaskId
from todo_app.contexts.tasks.domain.exceptions import TaskNotFoundError

if TYPE_CHECKING:
    from uuid import UUID

    from todo_app.contexts.tasks.domain.entities import Task
    from todo_app.contexts.tasks.domain.repositories import TaskRepository


async def get_task_or_raise(repository: TaskRepository, task_id: UUID) -> Task:
    """Load a task by its id, or raise the domain's not-found error."""
    task = await repository.get(TaskId(task_id))
    if task is None:
        raise TaskNotFoundError(task_id)
    return task
