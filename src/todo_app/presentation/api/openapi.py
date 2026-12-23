"""Documents the Keycloak login in the OpenAPI schema."""

from typing import TYPE_CHECKING, Any

from fastapi.openapi.utils import get_openapi

if TYPE_CHECKING:
    from fastapi import FastAPI


def document_keycloak_login(app: FastAPI, realm_url: str) -> None:
    """Add the Keycloak OAuth2 scheme so Swagger's Authorize button logs in via SSO."""
    oidc = f"{realm_url}/protocol/openid-connect"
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

    def openapi() -> dict[str, Any]:
        if app.openapi_schema is None:
            schema = get_openapi(title=app.title, version=app.version, routes=app.routes)
            schema.setdefault("components", {})["securitySchemes"] = {"keycloak": scheme}
            schema["security"] = [{"keycloak": []}]
            app.openapi_schema = schema
        return app.openapi_schema

    app.openapi = openapi
