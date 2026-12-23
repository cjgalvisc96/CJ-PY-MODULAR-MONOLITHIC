"""Request-context middleware, exercised by calling dispatch directly."""

from types import SimpleNamespace

from todo_app.presentation.api.middleware import RequestContextMiddleware


def _request(path: str = "/api/v1/tasks", method: str = "GET", headers: dict | None = None):
    return SimpleNamespace(
        url=SimpleNamespace(path=path),
        method=method,
        headers=headers or {},
        state=SimpleNamespace(),
    )


def _response(status_code: int = 200):
    return SimpleNamespace(status_code=status_code, headers={})


async def test_request_context_middleware_sets_correlation_id_and_logs():
    mw = RequestContextMiddleware(app=None)
    resp = _response(200)

    async def call_next(request):
        # the middleware must have stamped the request id before calling through
        assert request.state.request_id
        return resp

    out = await mw.dispatch(_request(headers={}), call_next)
    assert out is resp
    assert out.headers["x-request-id"]


async def test_request_context_middleware_preserves_incoming_request_id():
    mw = RequestContextMiddleware(app=None)
    resp = _response(200)

    async def call_next(_request):
        return resp

    out = await mw.dispatch(_request(headers={"x-request-id": "fixed-id"}), call_next)
    assert out.headers["x-request-id"] == "fixed-id"
