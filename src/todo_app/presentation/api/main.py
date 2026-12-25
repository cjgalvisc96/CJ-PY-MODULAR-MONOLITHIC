"""ASGI entrypoint for the HTTP API."""

import os

from todo_app.core.config import get_settings
from todo_app.core.container import build_container
from todo_app.core.logging import configure_logging
from todo_app.core.telemetry import configure_telemetry
from todo_app.presentation.api.app import create_app
from todo_app.presentation.api.metrics import PrometheusMiddleware

_APP_PATH = "todo_app.presentation.api.main:app"

settings = get_settings()
configure_logging(settings.log_level)

container = build_container(settings)
app = create_app(settings=settings, container=container)
# FastAPI traces and measures its own requests as soon as telemetry is configured.
configure_telemetry(settings, container.shared.database().engine)
# Outermost, so scraping /metrics is neither traced nor counted.
app = PrometheusMiddleware(app)


def main() -> None:
    """Console-script entry point (``todo-api``): serve the API."""
    port = int(os.environ.get("API_PORT", "8000"))
    reload = os.environ.get("API_RELOAD", "").lower() in {"1", "true", "yes", "on"}
    import uvicorn

    uvicorn.run(
        _APP_PATH,
        # Every interface of the container: what is reachable is decided when publishing its port.
        host="0.0.0.0",  # nosec B104
        port=port,
        reload=reload,
        reload_dirs=["src"] if reload else None,
    )


if __name__ == "__main__":
    main()
