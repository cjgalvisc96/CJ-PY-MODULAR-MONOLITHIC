import pytest

from todo_app.contexts.tasks.domain.entities import OwnerId, Task, TaskId

pytestmark = pytest.mark.asyncio


async def _add_task(container, title="T"):
    repo = container.tasks.task_repository()
    uow = container.shared.unit_of_work()
    task = Task.create(owner_id=OwnerId.generate(), title=title)
    async with uow.begin():
        await repo.add(task)
    return task


async def test_add_complete_and_soft_delete(container):
    repo = container.tasks.task_repository()
    uow = container.shared.unit_of_work()
    task = await _add_task(container, "Do it")

    async with uow.begin():
        loaded = await repo.get(task.id)
        loaded.complete()
        await repo.update(loaded)

    async with uow.begin():
        assert (await repo.get(task.id)).status.value == "completed"

    async with uow.begin():
        await repo.delete(task.id)

    async with uow.begin():
        # soft-deleted rows are invisible to the repository
        assert await repo.get(task.id) is None


async def test_list_filtering(container):
    repo = container.tasks.task_repository()
    uow = container.shared.unit_of_work()
    await _add_task(container, "A")
    await _add_task(container, "B")
    async with uow.begin():
        assert len(await repo.list()) == 2
        assert await repo.get(TaskId.generate()) is None


async def test_deleting_twice_is_a_noop_and_updating_a_missing_task_fails(container):
    repo = container.tasks.task_repository()
    task = await _add_task(container)
    async with container.shared.unit_of_work().begin():
        await repo.delete(task.id)
        await repo.delete(task.id)
        assert await repo.count() == 0
        with pytest.raises(ValueError):
            await repo.update(task)
