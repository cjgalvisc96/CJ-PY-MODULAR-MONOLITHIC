"""The /metrics endpoint: requests are counted and exposed in the Prometheus text format."""

import pytest
from httpx import ASGITransport, AsyncClient

from todo_app.presentation.api.metrics import PrometheusMiddleware


async def _app(scope, receive, send):
    status = 500 if scope["path"] == "/broken" else 201
    await send({"type": "http.response.start", "status": status, "headers": []})
    await send({"type": "http.response.body", "body": b"ok"})


async def _crashing_app(scope, receive, send):
    raise RuntimeError("boom")


def _client(app) -> AsyncClient:
    return AsyncClient(transport=ASGITransport(app=PrometheusMiddleware(app)), base_url="http://t")


async def test_requests_are_counted_by_method_and_status():
    async with _client(_app) as http:
        assert (await http.post("/things")).status_code == 201
        assert (await http.get("/broken")).status_code == 500
        metrics = (await http.get("/metrics")).text
    assert 'http_requests_total{method="POST",status="201"}' in metrics
    assert 'http_requests_total{method="GET",status="500"}' in metrics
    assert 'http_request_duration_seconds_count{method="POST"}' in metrics


async def test_scrapes_and_health_checks_are_not_counted():
    async with _client(_app) as http:
        await http.put("/health")
        await http.put("/metrics")
        assert 'method="PUT"' not in (await http.get("/metrics")).text


async def test_a_crash_counts_as_a_500():
    async with _client(_crashing_app) as http:
        with pytest.raises(RuntimeError):
            await http.delete("/things")
        assert (
            'http_requests_total{method="DELETE",status="500"}' in (await http.get("/metrics")).text
        )


async def test_other_protocols_pass_through():
    seen = []

    async def lifespan_app(scope, receive, send):
        seen.append(scope["type"])

    await PrometheusMiddleware(lifespan_app)({"type": "lifespan"}, None, None)
    assert seen == ["lifespan"]
