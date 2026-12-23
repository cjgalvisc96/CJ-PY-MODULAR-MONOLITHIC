"""Task persistence on SQLAlchemy."""

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import func, select

from todo_app.contexts.shared.infrastructure.database import current_session
from todo_app.contexts.tasks.domain.entities import OwnerId, Task, TaskId, TaskStatus
from todo_app.contexts.tasks.domain.repositories import TaskRepository
from todo_app.contexts.tasks.infrastructure.models import TaskModel

if TYPE_CHECKING:
    from sqlalchemy import Select


def _to_entity(model: TaskModel) -> Task:
    return Task(
        id=TaskId(model.id),
        owner_id=OwnerId(model.owner_id),
        title=model.title,
        description=model.description,
        status=TaskStatus.parse(model.status),
        due_date=model.due_date,
    )


def _filtered[S: Select[Any]](
    statement: S, owner_id: OwnerId | None, status: TaskStatus | None
) -> S:
    statement = statement.where(TaskModel.deleted_at.is_(None))
    if owner_id is not None:
        statement = statement.where(TaskModel.owner_id == owner_id.value)
    if status is not None:
        statement = statement.where(TaskModel.status == status.value)
    return statement


class SqlAlchemyTaskRepository(TaskRepository):
    async def _find(self, task_id: TaskId) -> TaskModel | None:
        model = await current_session().get(TaskModel, task_id.value)
        return None if model is None or model.deleted_at is not None else model

    async def add(self, task: Task) -> None:
        session = current_session()
        session.add(
            TaskModel(
                id=task.id.value,
                owner_id=task.owner_id.value,
                title=task.title,
                description=task.description,
                status=task.status.value,
                due_date=task.due_date,
            )
        )
        await session.flush()

    async def get(self, task_id: TaskId) -> Task | None:
        model = await self._find(task_id)
        return _to_entity(model) if model else None

    async def list(
        self,
        *,
        owner_id: OwnerId | None = None,
        status: TaskStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Task]:
        statement = (
            _filtered(select(TaskModel), owner_id, status)
            .order_by(TaskModel.created_at, TaskModel.id)
            .limit(limit)
            .offset(offset)
        )
        return [_to_entity(model) for model in await current_session().scalars(statement)]

    async def count(
        self, *, owner_id: OwnerId | None = None, status: TaskStatus | None = None
    ) -> int:
        statement = _filtered(select(func.count()).select_from(TaskModel), owner_id, status)
        return await current_session().scalar(statement) or 0

    async def update(self, task: Task) -> None:
        model = await self._find(task.id)
        if model is None:
            raise ValueError(f"Task not found for update: {task.id}")
        model.title = task.title
        model.description = task.description
        model.status = task.status.value
        model.due_date = task.due_date
        await current_session().flush()

    async def delete(self, task_id: TaskId) -> None:
        model = await self._find(task_id)
        if model is not None:
            model.deleted_at = datetime.now(UTC)
            await current_session().flush()
