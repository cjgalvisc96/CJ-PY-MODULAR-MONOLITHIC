"""Write use cases: one class per command, each with a single ``execute``."""

import logging
from typing import TYPE_CHECKING

from todo_app.contexts.shared.domain.exceptions import DomainValidationError
from todo_app.contexts.tasks.application.dto import CreateTaskInput, TaskOutput, UpdateTaskInput
from todo_app.contexts.tasks.application.lookup import get_task_or_raise
from todo_app.contexts.tasks.domain.entities import OwnerId, Task

if TYPE_CHECKING:
    from uuid import UUID

    from todo_app.contexts.shared.contracts.users import UserService
    from todo_app.contexts.shared.domain.events import EventPublisher
    from todo_app.contexts.tasks.domain.repositories import TaskRepository


logger = logging.getLogger(__name__)


class CreateTaskCommand:
    def __init__(
        self,
        repository: TaskRepository,
        users: UserService,
        publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._users = users
        self._publisher = publisher

    async def execute(self, data: CreateTaskInput) -> TaskOutput:
        owner = await self._users.get_user(data.owner_id)
        if owner is None or not owner.is_active:
            raise DomainValidationError(f"Owner is not a valid active user: {data.owner_id}")
        task = Task.create(
            owner_id=OwnerId(data.owner_id),
            title=data.title,
            description=data.description,
            due_date=data.due_date,
        )
        await self._repository.add(task)
        await self._publisher.publish_all(task.pull_events())
        logger.info("task.created", extra={"task_id": str(task.id.value)})
        return TaskOutput.from_entity(task)


class UpdateTaskCommand:
    def __init__(self, repository: TaskRepository) -> None:
        self._repository = repository

    async def execute(self, task_id: UUID, data: UpdateTaskInput) -> TaskOutput:
        task = await get_task_or_raise(self._repository, task_id)
        task.update_details(title=data.title, description=data.description, due_date=data.due_date)
        await self._repository.update(task)
        logger.info("task.updated", extra={"task_id": str(task_id)})
        return TaskOutput.from_entity(task)


class CompleteTaskCommand:
    def __init__(
        self,
        repository: TaskRepository,
        publisher: EventPublisher,
    ) -> None:
        self._repository = repository
        self._publisher = publisher

    async def execute(self, task_id: UUID) -> TaskOutput:
        task = await get_task_or_raise(self._repository, task_id)
        task.complete()
        await self._repository.update(task)
        await self._publisher.publish_all(task.pull_events())
        logger.info("task.completed", extra={"task_id": str(task_id)})
        return TaskOutput.from_entity(task)
