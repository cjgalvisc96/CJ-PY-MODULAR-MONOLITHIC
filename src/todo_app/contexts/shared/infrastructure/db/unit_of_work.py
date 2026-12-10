"""Unit of Work — one transaction per operation."""

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING

from todo_app.contexts.shared.infrastructure.db.scoped_session import (
    reset_current_session,
    set_current_session,
)

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from todo_app.contexts.shared.infrastructure.db.session import Database


class UnitOfWork:
    def __init__(self, database: Database) -> None:
        self._database = database

    @asynccontextmanager
    async def begin(self) -> AsyncIterator[None]:
        async with self._database.session() as session:
            token = set_current_session(session)
            try:
                yield
            finally:
                reset_current_session(token)
