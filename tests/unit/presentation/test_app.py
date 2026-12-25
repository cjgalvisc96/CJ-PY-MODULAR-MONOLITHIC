"""App factory: health checks, app assembly and lifespan — no client, no DB."""

from types import SimpleNamespace

from todo_app.core.config import Settings
from todo_app.presentation.api.app import create_app
from todo_app.presentation.api.health import check_health


class _DB:
    def __init__(self, ping_error: Exception | None = None) -> None:
        self._ping_error = ping_error
        self.disposed = False

    async def ping(self) -> None:
        if self._ping_error is not None:
            raise self._ping_error

    async def dispose(self) -> None:
        self.disposed = True


class _Cache:
    def __init__(self, ping_error: Exception | None = None) -> None:
        self._ping_error = ping_error
        self.closed = False

    async def ping(self) -> None:
        if self._ping_error is not None:
            raise self._ping_error

    async def close(self) -> None:
        self.closed = True


def _container(db: _DB, cache: _Cache) -> SimpleNamespace:
    return SimpleNamespace(shared=SimpleNamespace(database=lambda: db, cache=lambda: cache))


async def test_health_all_ok():
    healthy, body = await check_health(_container(_DB(), _Cache()))
    assert healthy
    assert body == {"status": "ok", "checks": {"database": "ok", "redis": "ok"}}


async def test_health_reports_every_failing_dependency():
    healthy, body = await check_health(
        _container(_DB(RuntimeError("secret-host")), _Cache(RuntimeError("secret-host")))
    )
    assert not healthy
    assert body["status"] == "degraded"
    # the cause is logged, never shown to the caller
    assert body["checks"] == {"database": "error", "redis": "error"}


def test_create_app_assembles_routes_and_metadata():
    app = create_app(container=_container(_DB(), _Cache()))
    assert app.title == "TODO App"
    paths = {getattr(route, "path", "") for route in app.routes}
    assert "/health" in paths
    # the three v1 routers were mounted under /api/v1
    assert any("/api/v1/tasks" in p for p in app.openapi()["paths"])


def test_openapi_documents_keycloak_login_and_auth_endpoint():
    settings = Settings(
        keycloak_url="http://keycloak:8080", keycloak_issuer="http://localhost:8080/realms/todo"
    )
    app = create_app(settings=settings, container=_container(_DB(), _Cache()))
    schema = app.openapi()
    flow = schema["components"]["securitySchemes"]["keycloak"]["flows"]["authorizationCode"]
    # the browser-facing (issuer) URL is documented, not the in-cluster one
    assert flow["authorizationUrl"] == (
        "http://localhost:8080/realms/todo/protocol/openid-connect/auth"
    )
    assert flow["tokenUrl"] == "http://localhost:8080/realms/todo/protocol/openid-connect/token"
    assert schema["security"] == [{"keycloak": []}]
    assert "/api/v1/auth/me" in schema["paths"]
    assert app.openapi() is schema  # cached
    assert app.swagger_ui_init_oauth["clientId"] == "todo-api"


def test_public_realm_url_is_derived_when_no_issuer_is_set():
    settings = Settings(keycloak_url="http://kc:8080/", keycloak_realm="acme", keycloak_issuer="")
    assert settings.keycloak_public_realm_url == "http://kc:8080/realms/acme"


async def test_lifespan_releases_connections_on_exit():
    db, cache = _DB(), _Cache()
    app = create_app(container=_container(db, cache))
    async with app.router.lifespan_context(app):
        assert not db.disposed
    assert db.disposed is True
    assert cache.closed is True


async def test_an_unreachable_redis_does_not_fail_the_shutdown():
    class _BrokenCache(_Cache):
        async def close(self) -> None:
            raise ConnectionError("redis down")

    db = _DB()
    app = create_app(container=_container(db, _BrokenCache()))
    async with app.router.lifespan_context(app):
        pass
    assert db.disposed is True
