"""API authentication and authorization."""

from collections.abc import Callable
from uuid import uuid4

from fastapi import Depends, Header, HTTPException, Request, status

from todo_app.contexts.shared.application.request_context import RequestContext
from todo_app.contexts.shared.domain.exceptions import AuthenticationError
from todo_app.core.config import Settings
from todo_app.core.di.container import ApplicationContainer


def get_container(request: Request) -> ApplicationContainer:
    return request.app.state.container


def get_settings_dep(request: Request) -> Settings:
    return request.app.state.settings


def _bearer_token(authorization: str | None) -> str | None:
    if not authorization:
        return None
    scheme, _, token = authorization.partition(" ")
    return token if scheme.lower() == "bearer" and token else None


async def get_request_context(
    request: Request,
    x_dev_roles: str | None = Header(default=None, include_in_schema=False),
    container: ApplicationContainer = Depends(get_container),
    settings: Settings = Depends(get_settings_dep),
) -> RequestContext:
    """Resolve the caller from a Keycloak bearer token (or the DEBUG-only X-Dev-Roles header).

    The bearer token is read from the raw header: the OAuth2 scheme that documents it is added
    to the OpenAPI schema by the app builder, which knows the Keycloak URLs.
    """
    token = _bearer_token(request.headers.get("authorization"))
    if token:
        try:
            claims = await container.users.authenticator().verify(token)
        except AuthenticationError as exc:
            raise HTTPException(
                status.HTTP_401_UNAUTHORIZED, detail=f"Invalid token: {exc}"
            ) from exc
        return RequestContext(user_id=claims.subject, roles=claims.roles)

    if settings.debug and x_dev_roles:
        roles = frozenset(r.strip() for r in x_dev_roles.split(",") if r.strip())
        return RequestContext(user_id=uuid4(), roles=roles)

    raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Missing or invalid credentials")


def require_role(role: str) -> Callable[..., RequestContext]:
    """Authorization dependency factory — gates on a Keycloak realm-role claim."""

    def _checker(ctx: RequestContext = Depends(get_request_context)) -> RequestContext:
        if not ctx.has_role(role):
            raise HTTPException(status.HTTP_403_FORBIDDEN, detail=f"Requires role: {role}")
        return ctx

    return _checker
