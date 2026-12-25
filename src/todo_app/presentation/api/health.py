"""Dependency health check backing ``GET /health`` — framework-agnostic."""

import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from todo_app.core.container import ApplicationContainer

logger = logging.getLogger(__name__)


async def check_health(container: ApplicationContainer) -> tuple[bool, dict[str, object]]:
    checks: dict[str, str] = {}
    for name, dependency in (
        ("database", container.shared.database),
        ("redis", container.shared.cache),
    ):
        try:
            await dependency().ping()
            checks[name] = "ok"
        except Exception:
            # The endpoint is public: the cause (hosts, users) goes to the logs only.
            logger.warning("health.%s_unavailable", name, exc_info=True)
            checks[name] = "error"
    healthy = all(value == "ok" for value in checks.values())
    return healthy, {"status": "ok" if healthy else "degraded", "checks": checks}
