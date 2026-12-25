"""Shared fixtures: every test that needs persistence gets a throwaway SQLite database."""

import os
from typing import TYPE_CHECKING

import pytest_asyncio

from todo_app.contexts.shared.infrastructure.database import Base
from todo_app.core.config import Settings
from todo_app.core.container import ApplicationContainer, build_container

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

# Tests are always a local run, whatever environment .env describes.
os.environ["OWNER"] = "local"


@pytest_asyncio.fixture
async def container(tmp_path) -> AsyncIterator[ApplicationContainer]:
    # No Redis in the tests: a disabled cache answers its own health check.
    container = build_container(Settings(debug=True, cache_enable=False))
    container.config.database_dsn.from_value(f"sqlite+aiosqlite:///{tmp_path / 'test.db'}")
    database = container.shared.database()
    async with database.engine.begin() as connection:
        # Importing the container imported every model, so the metadata is complete.
        await connection.run_sync(Base.metadata.create_all)
    yield container
    await database.dispose()
