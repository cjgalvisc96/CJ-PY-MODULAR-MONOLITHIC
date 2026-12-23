# syntax=docker/dockerfile:1

# --- Base: shared Python + uv layer -----------------------------------------
FROM docker.io/library/python:3.14-slim AS base
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH"
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/
WORKDIR /app

# --- Builder: resolve + install runtime dependencies (cached on lockfile) ---
FROM base AS builder
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-default-groups --no-install-project
COPY README.md ./
COPY src ./src
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-default-groups

# --- Dev: hot reload for local development ----------------------------------
# The project is installed editable, so the `./src` bind mount from
# the compose file is what runs; API_RELOAD=1 restarts the server on change.
FROM base AS dev
COPY --from=builder /opt/venv /opt/venv
COPY --from=builder /app /app
ENV API_RELOAD=1
EXPOSE 8000
CMD ["todo-api"]

# --- Prod: lean runtime image -----------------------------------------------
FROM base AS prod
COPY --from=builder /opt/venv /opt/venv
COPY --from=builder /app /app
# The db-init Job copies the migrations out of this image.
COPY migrations ./migrations
RUN useradd --create-home --uid 1000 appuser && chown -R appuser /app
USER appuser
EXPOSE 8000
CMD ["todo-api"]
