"""FastAPI application factory."""

from contextlib import asynccontextmanager, suppress
from typing import TYPE_CHECKING

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from todo_app import __version__
from todo_app.core.config import Settings, get_settings
from todo_app.core.container import ApplicationContainer, build_container
from todo_app.presentation.api.error_handlers import register_error_handlers
from todo_app.presentation.api.health import check_health
from todo_app.presentation.api.middleware import RateLimitMiddleware, RequestContextMiddleware
from todo_app.presentation.api.openapi import document_keycloak_login
from todo_app.presentation.api.v1.ai.routers import router as ai_router
from todo_app.presentation.api.v1.auth.routers import router as auth_router
from todo_app.presentation.api.v1.tasks.routers import router as tasks_router
from todo_app.presentation.api.v1.users.routers import router as users_router

if TYPE_CHECKING:
    from collections.abc import AsyncIterator


def create_app(
    settings: Settings | None = None, container: ApplicationContainer | None = None
) -> FastAPI:
    settings = settings or get_settings()
    container = container or build_container(settings)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        await container.shared.database().dispose()
        with suppress(Exception):  # an unreachable Redis must not fail the shutdown
            await container.shared.cache().close()

    app = FastAPI(
        title="TODO App",
        version=__version__,
        debug=settings.debug,
        lifespan=lifespan,
        swagger_ui_init_oauth={
            "clientId": settings.keycloak_client_id,
            "usePkceWithAuthorizationCodeGrant": True,
        },
        # FastAPI traces and measures its own requests once telemetry is configured
        # (core/telemetry.py); health checks would only flood the traces.
        telemetry={"exclude": lambda scope: scope.get("path") == "/health"},
    )
    app.state.container = container
    app.state.settings = settings
    # The last one added is the outermost.
    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(
        RateLimitMiddleware,
        limit=settings.rate_limit_requests,
        window=settings.rate_limit_window_seconds,
        enabled=settings.rate_limit_enabled,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=settings.cors_allow_credentials,
        allow_methods=[m.strip() for m in settings.cors_allow_methods.split(",")],
        allow_headers=[h.strip() for h in settings.cors_allow_headers.split(",")],
    )
    register_error_handlers(app)

    @app.get("/health", tags=["meta"])
    async def health() -> JSONResponse:
        healthy, body = await check_health(container)
        return JSONResponse(status_code=200 if healthy else 503, content=body)

    @app.get("/", tags=["meta"])
    async def root() -> dict[str, str]:
        return {"service": settings.app_name, "docs": "/docs"}

    for router in (auth_router, users_router, tasks_router, ai_router):
        app.include_router(router, prefix="/api/v1")
    document_keycloak_login(app, settings.keycloak_public_realm_url)
    return app
