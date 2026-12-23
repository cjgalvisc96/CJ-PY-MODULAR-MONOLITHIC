"""Unit tests for shared infrastructure primitives (with fakes — no real I/O)."""

import pytest

from todo_app.contexts.shared.application.request_context import RequestContext
from todo_app.contexts.shared.domain.entities import EntityId
from todo_app.contexts.shared.domain.events import DomainEvent
from todo_app.contexts.shared.infrastructure.cache import RedisCache
from todo_app.contexts.shared.infrastructure.database import current_session
from todo_app.contexts.shared.infrastructure.event_bus import (
    InMemoryEventPublisher,
)


# --- request context ---------------------------------------------------------
def test_request_context_roles():
    ctx = RequestContext(roles=frozenset({"admin"}))
    assert ctx.has_role("admin")
    assert not ctx.has_role("member")


def test_entity_id_str():
    eid = EntityId.generate()
    assert str(eid) == str(eid.value)


# --- scoped session ----------------------------------------------------------
async def test_current_session_requires_active_session():
    with pytest.raises(RuntimeError):
        current_session()


# --- redis cache (fake redis) ------------------------------------------------
class _FakeRedis:
    def __init__(self):
        self.store: dict[str, bytes] = {}

    async def get(self, k):
        return self.store.get(k)

    async def set(self, k, v, ex=None):
        self.store[k] = v.encode() if isinstance(v, str) else v

    async def delete(self, k):
        self.store.pop(k, None)

    async def ping(self):
        return True

    async def aclose(self):
        return None


async def test_redis_cache_roundtrip_and_namespace_guard():
    cache = RedisCache(_FakeRedis(), enabled=True, namespaces=("users",))
    assert await cache.get("users", "k") is None
    await cache.set("users", "k", "v")
    assert await cache.get("users", "k") == "v"
    await cache.invalidate("users", "k")
    assert await cache.get("users", "k") is None
    assert await cache.ping() is True
    with pytest.raises(ValueError):
        await cache.set("unknown", "k", "v")
    await cache.close()


async def test_redis_cache_disabled_is_noop():
    cache = RedisCache(_FakeRedis(), enabled=False)
    await cache.set("x", "k", "v")
    assert await cache.get("x", "k") is None
    await cache.invalidate("x", "k")
    assert await cache.ping() is True


# --- event bus ---------------------------------------------------------------
async def test_event_bus_dispatches_to_subscribers():
    bus = InMemoryEventPublisher()
    seen = []

    async def handler(event):
        seen.append(event)

    bus.subscribe("DomainEvent", handler)
    await bus.publish_all([DomainEvent(), DomainEvent()])
    assert len(seen) == 2
