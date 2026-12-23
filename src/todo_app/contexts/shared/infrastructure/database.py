"""SQLAlchemy persistence: declarative base, engine and Unit of Work."""

import uuid
from contextlib import asynccontextmanager
from contextvars import ContextVar
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime, Uuid, func, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

if TYPE_CHECKING:
    from collections.abc import AsyncIterator


class Base(DeclarativeBase):
    pass


class BaseModel(Base):
    """Abstract base carrying the columns every table has (id, audit, soft delete)."""

    __abstract__ = True

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    updated_by: Mapped[uuid.UUID | None] = mapped_column(Uuid)


class Database:
    def __init__(
        self, dsn: str, *, echo: bool = False, pool_size: int = 10, max_overflow: int = 20
    ) -> None:
        options: dict[str, Any] = {"echo": echo}
        if not dsn.startswith("sqlite"):  # SQLite (tests) takes no pool sizing
            options.update(pool_size=pool_size, max_overflow=max_overflow, pool_pre_ping=True)
        self.engine: AsyncEngine = create_async_engine(dsn, **options)

    async def ping(self) -> bool:
        async with self.engine.connect() as connection:
            await connection.execute(select(1))
        return True

    async def dispose(self) -> None:
        await self.engine.dispose()


_session: ContextVar[AsyncSession | None] = ContextVar("session", default=None)


def current_session() -> AsyncSession:
    """The session of the Unit of Work in progress — what repositories work on."""
    session = _session.get()
    if session is None:
        raise RuntimeError("No active database session; open a UnitOfWork first")
    return session


class UnitOfWork:
    """One transaction per operation: commits on success, rolls back on error."""

    def __init__(self, database: Database) -> None:
        self._database = database

    @asynccontextmanager
    async def begin(self) -> AsyncIterator[None]:
        session = AsyncSession(self._database.engine, expire_on_commit=False)
        async with session, session.begin():
            token = _session.set(session)
            try:
                yield
            finally:
                _session.reset(token)
