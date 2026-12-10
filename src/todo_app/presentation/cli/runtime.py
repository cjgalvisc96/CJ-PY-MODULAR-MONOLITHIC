"""CLI runtime helpers — share the same ApplicationContainer and use cases as the API."""

import asyncio
from typing import TYPE_CHECKING

from todo_app.core.config import get_settings
from todo_app.core.di.container import ApplicationContainer, build_container

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

_container: ApplicationContainer | None = None


def container() -> ApplicationContainer:
    global _container
    if _container is None:
        _container = build_container(get_settings())
    return _container


def run(coro_factory: Callable[[], Awaitable]):
    """Run a use case inside a Unit of Work."""

    async def _run():
        async with container().shared.unit_of_work().begin():
            return await coro_factory()

    return asyncio.run(_run())
