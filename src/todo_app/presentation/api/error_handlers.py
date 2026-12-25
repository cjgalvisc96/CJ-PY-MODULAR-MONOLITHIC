"""Translates domain exceptions into HTTP responses at the transport boundary."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from todo_app.contexts.shared.domain.exceptions import DomainError
from todo_app.presentation.api.errors import to_http_error


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    async def handle_domain_error(_: Request, exc: DomainError) -> JSONResponse:
        status, body = to_http_error(exc)
        headers = {"WWW-Authenticate": "Bearer"} if status == 401 else None
        return JSONResponse(status_code=status, content=body, headers=headers)
