"""Maps domain exceptions to HTTP status codes — framework-agnostic."""

from todo_app.contexts.shared.domain.exceptions import (
    AuthenticationError,
    ConflictError,
    DomainError,
    DomainValidationError,
    EntityNotFoundError,
    PermissionDeniedError,
)

_STATUS_MAP: dict[type[DomainError], int] = {
    AuthenticationError: 401,
    PermissionDeniedError: 403,
    EntityNotFoundError: 404,
    ConflictError: 409,
    DomainValidationError: 422,
}


def to_http_error(exc: DomainError) -> tuple[int, dict[str, str]]:
    """Return the ``(status, body)`` an API must answer with for a domain error."""
    status = next((code for kind, code in _STATUS_MAP.items() if isinstance(exc, kind)), 400)
    return status, {"error": type(exc).__name__, "detail": str(exc)}
