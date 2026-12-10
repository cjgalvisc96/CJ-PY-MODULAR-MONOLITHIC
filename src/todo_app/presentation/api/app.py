"""FastAPI application assembled via a Builder."""

from contextlib import asynccontextmanager, suppress
from typing import TYPE_CHECKING

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse

from todo_app.core.config import Settings, get_settings
from todo_app.core.di.container import ApplicationContainer, build_container
from todo_app.presentation.api.errors import register_exception_handlers
from todo_app.presentation.api.middleware.rate_limit import RateLimitMiddleware
from todo_app.presentation.api.middleware.request_context_middleware import RequestContextMiddleware
from todo_app.presentation.api.v1.ai.routers import router as ai_router
from todo_app.presentation.api.v1.auth.routers import router as auth_router
from todo_app.presentation.api.v1.tasks.routers import router as tasks_router
from todo_app.presentation.api.v1.users.routers import router as users_router

if TYPE_CHECKING:
    from collections.abc import AsyncIterator


class ApiBuilder:
    def __init__(
        self, settings: Settings | None = None, container: ApplicationContainer | None = None
    ) -> None:
        self._settings = settings or get_settings()
        self._container = container or build_container(self._settings)

    def mount_di_container(self, container: ApplicationContainer | None = None) -> ApiBuilder:
        if container is not None:
            self._container = container
        return self

    async def check_dependencies(self) -> dict[str, str]:
        """Backs /health — pings DB and Redis."""
        statuses: dict[str, str] = {}
        try:
            await self._container.shared.database().ping()
            statuses["database"] = "ok"
        except Exception as exc:
            statuses["database"] = f"error: {exc}"
        try:
            await self._container.shared.cache().ping()
            statuses["redis"] = "ok"
        except Exception as exc:
            statuses["redis"] = f"error: {exc}"
        return statuses

    def _configure_middleware(self, app: FastAPI) -> None:
        app.add_middleware(RequestContextMiddleware)
        app.add_middleware(
            RateLimitMiddleware,
            limit=self._settings.rate_limit_requests,
            window=self._settings.rate_limit_window_seconds,
            enabled=self._settings.rate_limit_enabled,
        )
        app.add_middleware(
            CORSMiddleware,
            allow_origins=self._settings.cors_origin_list,
            allow_credentials=self._settings.cors_allow_credentials,
            allow_methods=[m.strip() for m in self._settings.cors_allow_methods.split(",")],
            allow_headers=[h.strip() for h in self._settings.cors_allow_headers.split(",")],
        )

    def _register_routes(self, app: FastAPI) -> None:
        @app.get("/health", tags=["meta"])
        async def health() -> JSONResponse:
            statuses = await self.check_dependencies()
            healthy = all(v == "ok" for v in statuses.values())
            return JSONResponse(
                status_code=200 if healthy else 503,
                content={"status": "ok" if healthy else "degraded", "checks": statuses},
            )

        @app.get("/", tags=["meta"])
        async def root() -> dict[str, str]:
            return {"service": self._settings.otel_service_name, "docs": "/docs"}

    def _register_routers(self, app: FastAPI) -> None:
        for router in (auth_router, users_router, tasks_router, ai_router):
            app.include_router(router, prefix="/api/v1")

    def _document_auth(self, app: FastAPI) -> None:
        """Add the Keycloak OAuth2 scheme so Swagger's Authorize button logs in via SSO."""
        oidc = f"{self._settings.keycloak_public_realm_url}/protocol/openid-connect"
        scheme = {
            "type": "oauth2",
            "flows": {
                "authorizationCode": {
                    "authorizationUrl": f"{oidc}/auth",
                    "tokenUrl": f"{oidc}/token",
                    "scopes": {},
                }
            },
        }

        def openapi() -> dict:
            if app.openapi_schema is None:
                schema = get_openapi(title=app.title, version=app.version, routes=app.routes)
                schema.setdefault("components", {})["securitySchemes"] = {"keycloak": scheme}
                schema["security"] = [{"keycloak": []}]
                app.openapi_schema = schema
            return app.openapi_schema

        app.openapi = openapi

    def _mount_metrics(self, app: FastAPI) -> None:
        """Expose Prometheus metrics at /metrics for scrape-based platforms."""
        from todo_app.presentation.api.metrics import (
            METRICS_PATH,
            PrometheusMiddleware,
            metrics_endpoint,
        )

        app.add_middleware(PrometheusMiddleware)
        app.add_route(METRICS_PATH, metrics_endpoint, include_in_schema=False)

    def _create_lifespan(self):
        container = self._container
        settings = self._settings

        @asynccontextmanager
        async def lifespan(app: FastAPI) -> AsyncIterator[None]:
            app.state.container = container
            app.state.settings = settings
            with suppress(Exception):
                await container.shared.database().ping()
            yield
            await container.shared.database().dispose()
            with suppress(Exception):
                await container.shared.cache().close()

        return lifespan

    def create_api(self) -> FastAPI:
        app = FastAPI(
            title="TODO App",
            version="0.1.0",
            debug=self._settings.debug,
            lifespan=self._create_lifespan(),
            swagger_ui_init_oauth={
                "clientId": self._settings.keycloak_client_id,
                "usePkceWithAuthorizationCodeGrant": True,
            },
        )
        app.state.container = self._container
        app.state.settings = self._settings
        self._configure_middleware(app)
        self._register_routes(app)
        self._register_routers(app)
        self._document_auth(app)
        self._mount_metrics(app)
        register_exception_handlers(app)
        return app


def create_app(
    settings: Settings | None = None, container: ApplicationContainer | None = None
) -> FastAPI:
    return ApiBuilder(settings, container).create_api()
