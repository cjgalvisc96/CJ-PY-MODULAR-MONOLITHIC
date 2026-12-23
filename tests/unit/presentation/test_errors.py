import pytest

from todo_app.contexts.shared.domain.exceptions import (
    AuthenticationError,
    ConflictError,
    DomainError,
    DomainValidationError,
    EntityNotFoundError,
    PermissionDeniedError,
)
from todo_app.presentation.api.errors import to_http_error


@pytest.mark.parametrize(
    ("exc", "status"),
    [
        (EntityNotFoundError("Task", 1), 404),
        (ConflictError("dup"), 409),
        (DomainValidationError("bad"), 422),
        (PermissionDeniedError("nope"), 403),
        (AuthenticationError("who"), 401),
        (DomainError("other"), 400),
    ],
)
def test_domain_errors_map_to_http_status(exc, status):
    code, body = to_http_error(exc)
    assert code == status
    assert body == {"error": type(exc).__name__, "detail": str(exc)}
