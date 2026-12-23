"""Dependency health check backing ``GET /health`` — framework-agnostic."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from todo_app.core.container import ApplicationContainer


async def check_health(container: ApplicationContainer) -> tuple[bool, dict[str, object]]:
    checks: dict[str, str] = {}
    for name, dependency in (
        ("database", container.shared.database),
        ("redis", container.shared.cache),
    ):
        try:
            await dependency().ping()
            checks[name] = "ok"
        except Exception as exc:
            checks[name] = f"error: {exc}"
    healthy = all(value == "ok" for value in checks.values())
    return healthy, {"status": "ok" if healthy else "degraded", "checks": checks}
