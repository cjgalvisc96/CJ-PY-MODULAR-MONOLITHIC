"""Each context's implementation of its contract, against the real repositories."""

from uuid import uuid4

import pytest

from todo_app.contexts.shared.domain.value_objects import Email
from todo_app.contexts.tasks.domain.entities import OwnerId, Task
from todo_app.contexts.users.domain.entities import User

pytestmark = pytest.mark.asyncio


async def test_users_contract_finds_and_misses(container):
    service = container.users.user_service()
    uow = container.shared.unit_of_work()
    user = User.register(email=Email("a@b.com"), full_name="Ann")
    async with uow.begin():
        await container.users.user_repository().add(user)

    async with uow.begin():
        summary = await service.get_user(user.id.value)
        assert summary is not None and summary.full_name == "Ann" and summary.is_active
        assert await service.get_user(uuid4()) is None


async def test_tasks_contract_lists_for_owner(container):
    service = container.tasks.task_service()
    uow = container.shared.unit_of_work()
    owner = OwnerId.generate()
    async with uow.begin():
        repo = container.tasks.task_repository()
        await repo.add(Task.create(owner_id=owner, title="A"))
        await repo.add(Task.create(owner_id=owner, title="B"))

    async with uow.begin():
        summaries = await service.list_tasks_for_owner(owner.value)
        assert {t.title for t in summaries} == {"A", "B"}
