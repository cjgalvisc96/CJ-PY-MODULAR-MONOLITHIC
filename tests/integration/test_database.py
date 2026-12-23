import pytest

from todo_app.contexts.shared.domain.value_objects import Email
from todo_app.contexts.shared.infrastructure.database import Database, current_session
from todo_app.contexts.users.domain.entities import User
from todo_app.core.config import Settings


async def test_database_ping():
    database = Database("sqlite+aiosqlite:///:memory:")
    assert await database.ping() is True
    await database.dispose()


def test_database_sizes_the_pool_for_server_databases():
    database = Database(Settings().database_dsn, pool_size=3, max_overflow=1)
    assert database.engine.pool.size() == 3  # type: ignore[attr-defined]


async def test_unit_of_work_rolls_back_on_error(container):
    repository = container.users.user_repository()
    uow = container.shared.unit_of_work()
    with pytest.raises(ZeroDivisionError):
        async with uow.begin():
            await repository.add(User.register(email=Email("a@b.com"), full_name="Ann"))
            _ = 1 / 0
    async with uow.begin():
        assert await repository.count() == 0
    with pytest.raises(RuntimeError):
        current_session()  # the session ends with its Unit of Work
