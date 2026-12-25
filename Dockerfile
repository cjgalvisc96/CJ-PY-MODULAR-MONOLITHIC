# syntax=docker/dockerfile:1

# --- Base: shared Python layer ----------------------------------------------
FROM docker.io/library/python:3.14-slim AS base
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH"
WORKDIR /app

# --- Builder: resolve + install runtime dependencies (cached on lockfile) ---
FROM base AS builder
COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /usr/local/bin/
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
# Security fixes released since the base image was built; pip is not needed at run time.
RUN apt-get update && apt-get upgrade --yes && rm -rf /var/lib/apt/lists/* \
    && pip uninstall --yes --root-user-action=ignore pip \
    && useradd --create-home --uid 1000 appuser
COPY --from=builder /opt/venv /opt/venv
COPY --from=builder --chown=appuser /app /app
# The db-init Job copies the migrations out of this image.
COPY --chown=appuser migrations ./migrations
USER appuser
EXPOSE 8000
CMD ["todo-api"]
