"""Wires the shared kernel."""

from dependency_injector import containers, providers
from redis.asyncio import Redis

from todo_app.contexts.shared.infrastructure.cache import RedisCache
from todo_app.contexts.shared.infrastructure.database import Database, UnitOfWork
from todo_app.contexts.shared.infrastructure.event_bus import (
    InMemoryEventPublisher,
)


class SharedContainer(containers.DeclarativeContainer):
    config = providers.Configuration()

    database = providers.Singleton(
        Database,
        dsn=config.database_dsn,
        echo=config.db_echo,
        pool_size=config.db_pool_size,
        max_overflow=config.db_pool_max_overflow,
    )

    unit_of_work = providers.Factory(UnitOfWork, database=database)

    redis = providers.Singleton(Redis.from_url, config.redis_dsn)

    cache = providers.Singleton(
        RedisCache,
        redis=redis,
        enabled=config.cache_enable,
        namespaces=config.cache_namespace_tuple,
    )

    event_publisher = providers.Singleton(InMemoryEventPublisher)
