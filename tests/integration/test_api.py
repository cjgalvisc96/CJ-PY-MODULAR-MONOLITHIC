"""The HTTP API end to end: real requests through the ASGI app onto the test database."""

from typing import TYPE_CHECKING
from uuid import uuid4

import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from todo_app.core.config import Settings
from todo_app.presentation.api.app import create_app

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

USERS, TASKS, SUGGESTIONS = "/api/v1/users", "/api/v1/tasks", "/api/v1/ai/suggestions"
ADMIN = {"X-Dev-Roles": "admin,member"}


@pytest_asyncio.fixture
async def client(container) -> AsyncIterator[AsyncClient]:
    settings = Settings(debug=True, cache_enable=False, rate_limit_enabled=False)
    app = create_app(settings=settings, container=container)
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test", headers=ADMIN
    ) as http:
        yield http


async def _register(client: AsyncClient, email: str = "ann@example.com") -> dict:
    created = await client.post(USERS, json={"email": email, "full_name": "Ann"})
    assert created.status_code == 201
    return created.json()


async def test_health_and_root(client):
    health = await client.get("/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok", "checks": {"database": "ok", "redis": "ok"}}
    assert (await client.get("/")).json()["service"] == "todo-app"


async def test_health_reports_degraded_database(client, container):
    async def failing_ping() -> bool:
        raise ConnectionError("cannot reach secret-host")

    container.shared.database().ping = failing_ping
    health = await client.get("/health")
    assert health.status_code == 503
    # the cause is logged, never shown to the caller
    assert health.json() == {"status": "degraded", "checks": {"database": "error", "redis": "ok"}}


async def test_every_endpoint_requires_credentials(client):
    del client.headers["X-Dev-Roles"]
    for path in (USERS, TASKS, SUGGESTIONS, "/api/v1/auth/me"):
        refused = await client.get(path)
        assert (refused.status_code, refused.json()["error"]) == (401, "AuthenticationError")
        assert refused.headers["www-authenticate"] == "Bearer"


async def test_only_admins_manage_users(client):
    member = {"X-Dev-Roles": "member"}
    payload = {"email": "bob@example.com", "full_name": "Bob"}
    assert (await client.post(USERS, json=payload, headers=member)).status_code == 403


async def test_user_roundtrip(client):
    user = await _register(client)
    url = f"{USERS}/{user['id']}"
    assert (await client.get(url)).json() == user
    promoted = await client.patch(f"{url}/role", json={"role": "admin"})
    assert promoted.json()["role"] == "admin"
    assert (await client.get(USERS)).json()["total"] == 1


async def test_task_roundtrip(client):
    owner = await _register(client)
    created = await client.post(TASKS, json={"owner_id": owner["id"], "title": "Ship"})
    assert created.status_code == 201
    url = f"{TASKS}/{created.json()['id']}"
    assert (await client.patch(url, json={"title": "Ship it"})).json()["title"] == "Ship it"
    assert (await client.post(f"{url}/complete")).json()["status"] == "completed"
    assert (await client.get(url)).json()["title"] == "Ship it"
    done = await client.get(TASKS, params={"status_filter": "completed", "limit": 1})
    assert (done.json()["total"], done.json()["limit"]) == (1, 1)


async def test_tasks_are_listed_in_the_order_they_were_created(client):
    owner = await _register(client)
    # Quick enough for several to get the same creation time from the database.
    titles = [f"Task {number}" for number in range(10)]
    for title in titles:
        await client.post(TASKS, json={"owner_id": owner["id"], "title": title})
    listed = (await client.get(TASKS, params={"limit": 10})).json()["items"]
    assert [task["title"] for task in listed] == titles


async def test_suggestion_uses_the_owners_tasks(client):
    owner = await _register(client)
    await client.post(TASKS, json={"owner_id": owner["id"], "title": "Ship"})
    suggestion = await client.post(SUGGESTIONS, json={"owner_id": owner["id"]})
    assert suggestion.json()["status"] == "completed"
    assert "[pending] Ship" in suggestion.json()["prompt"]
    assert (await client.get(SUGGESTIONS)).json()["total"] == 1


async def test_domain_errors_become_http_errors(client):
    missing = await client.get(f"{TASKS}/{uuid4()}")
    assert (missing.status_code, missing.json()["error"]) == (404, "TaskNotFoundError")
    unknown_owner = await client.post(TASKS, json={"owner_id": str(uuid4()), "title": "x"})
    assert unknown_owner.status_code == 422
    await _register(client)
    again = await client.post(USERS, json={"email": "ann@example.com", "full_name": "Ann"})
    assert (again.status_code, again.json()["error"]) == (409, "EmailAlreadyRegisteredError")


async def test_invalid_payload_is_rejected(client):
    assert (await client.post(TASKS, json={})).status_code == 422
    malformed = await client.post(
        TASKS, content="{not json", headers={"content-type": "application/json"}
    )
    assert malformed.status_code == 422
