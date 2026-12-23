"""Prometheus scrape endpoint (``/metrics``), for platforms that pull metrics.

Counters live in the process: with several workers, each scrape answers for one of them.
"""

import time
from typing import Any

from prometheus_client import Counter, Histogram, make_asgi_app

REQUESTS = Counter("http_requests_total", "Total HTTP requests", ["method", "status"])
LATENCY = Histogram("http_request_duration_seconds", "HTTP request latency (seconds)", ["method"])

METRICS_PATH = "/metrics"
_NOT_COUNTED = frozenset({METRICS_PATH, "/health"})  # scrapes and health checks are not traffic


class PrometheusMiddleware:
    """ASGI middleware: serves ``/metrics`` and counts every other request."""

    def __init__(self, app: Any) -> None:
        self._app = app
        self._metrics = make_asgi_app()

    async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        if scope["type"] == "http" and scope["path"] == METRICS_PATH:
            await self._metrics(scope, receive, send)
            return
        if scope["type"] != "http" or scope["path"] in _NOT_COUNTED:
            await self._app(scope, receive, send)
            return

        method, status, started = scope["method"], "500", time.perf_counter()

        async def record_status(message: dict[str, Any]) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = str(message["status"])
            await send(message)

        try:
            await self._app(scope, receive, record_status)
        finally:
            LATENCY.labels(method).observe(time.perf_counter() - started)
            REQUESTS.labels(method, status).inc()
