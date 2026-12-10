"""Auth dependencies, invoked directly (no FastAPI request cycle)."""

from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException

from todo_app.contexts.shared.application.request_context import RequestContext
from todo_app.contexts.shared.domain.exceptions import AuthenticationError
from todo_app.presentation.api.dependencies import (
    _bearer_token,
    get_container,
    get_request_context,
    get_settings_dep,
    require_role,
)


def test_get_container_and_settings_read_app_state():
    container = object()
    settings = object()
    request = SimpleNamespace(
        app=SimpleNamespace(state=SimpleNamespace(container=container, settings=settings))
    )
    assert get_container(request) is container
    assert get_settings_dep(request) is settings


@pytest.mark.parametrize(
    ("header", "expected"),
    [
        (None, None),
        ("", None),
        ("Bearer abc.def", "abc.def"),
        ("bearer abc.def", "abc.def"),
        ("Basic abc", None),
        ("Bearer ", None),
    ],
)
def test_bearer_token_parsing(header, expected):
    assert _bearer_token(header) == expected


def _container_with_auth(authenticator):
    return SimpleNamespace(users=SimpleNamespace(authenticator=lambda: authenticator))


def _request(authorization: str | None = None) -> SimpleNamespace:
    return SimpleNamespace(headers={"authorization": authorization} if authorization else {})


async def test_bearer_token_path_returns_verified_identity():
    subject = uuid4()

    class _Auth:
        async def verify(self, token):
            assert token == "good.token"
            return SimpleNamespace(subject=subject, roles=frozenset({"admin"}))

    ctx = await get_request_context(
        request=_request("Bearer good.token"),
        x_dev_roles=None,
        container=_container_with_auth(_Auth()),
        settings=SimpleNamespace(debug=False),
    )
    assert ctx.user_id == subject
    assert ctx.has_role("admin")


async def test_invalid_bearer_token_raises_401():
    class _Auth:
        async def verify(self, token):
            raise AuthenticationError("expired")

    with pytest.raises(HTTPException) as ei:
        await get_request_context(
            request=_request("Bearer bad"),
            x_dev_roles=None,
            container=_container_with_auth(_Auth()),
            settings=SimpleNamespace(debug=False),
        )
    assert ei.value.status_code == 401


async def test_debug_dev_roles_header_builds_context():
    ctx = await get_request_context(
        request=_request(),
        x_dev_roles="admin, member",
        container=SimpleNamespace(),
        settings=SimpleNamespace(debug=True),
    )
    assert ctx.has_role("admin")
    assert ctx.has_role("member")


async def test_dev_roles_header_is_ignored_outside_debug():
    with pytest.raises(HTTPException) as ei:
        await get_request_context(
            request=_request(),
            x_dev_roles="admin",
            container=SimpleNamespace(),
            settings=SimpleNamespace(debug=False),
        )
    assert ei.value.status_code == 401


async def test_no_credentials_raises_401():
    with pytest.raises(HTTPException) as ei:
        await get_request_context(
            request=_request(),
            x_dev_roles=None,
            container=SimpleNamespace(),
            settings=SimpleNamespace(debug=True),
        )
    assert ei.value.status_code == 401


def test_require_role_allows_and_denies():
    checker = require_role("admin")
    admin = RequestContext(roles=frozenset({"admin"}))
    assert checker(admin) is admin

    member = RequestContext(roles=frozenset({"member"}))
    with pytest.raises(HTTPException) as ei:
        checker(member)
    assert ei.value.status_code == 403
