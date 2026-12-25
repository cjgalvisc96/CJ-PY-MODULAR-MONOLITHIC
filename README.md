# TODO App — Modular Monolith (DDD)

A TODO service built as a **modular monolith** with **Domain-Driven Design** on
**Python 3.14**. One deployable unit, four bounded contexts, and boundaries that are checked by
tooling rather than by convention.

| | |
|---|---|
| **Contexts** | `users`, `tasks`, `ai`, plus the `shared` kernel |
| **Layering** | `domain → application → infrastructure`, wired by one `container.py` per context |
| **Identity** | Keycloak SSO: one realm, `admin` / `member` realm roles carried in the access token |
| **AI** | Task suggestions behind an `LlmClient` port, implemented by an Amazon Bedrock adapter |
| **Interfaces** | FastAPI (`/api/v1`) and a Typer CLI, both calling the same use cases |

![Swagger UI with the Authorize button and the auth, users, tasks and ai endpoints](docs/assets/screenshots/api-swagger.png)

## Quick start

```bash
task env:create      # uv venv (Python 3.14) + deps + .env
task docker:up       # floci → terraform → atlas migrations → seed → API
```

That one command gives a provisioned, migrated and seeded stack:

| URL | What |
|---|---|
| <http://localhost:8000/docs> | Swagger (live API reference) |
| <http://localhost:8000/health> | Health check (database + Redis) |
| <http://localhost:8000/metrics> | Prometheus metrics |
| <http://localhost:8080> | Keycloak (admin console: `admin` / `admin`, realm `todo`) |

`task docker:down` tears it down and `task help` lists every command. To run it the production way
(built by a pipeline, deployed by Argo CD), follow **Option B** on the [Launch](docs/launch.md) page.

### Try the API

The local Keycloak imports the `todo` realm with three demo users (password `changeme`):
`admin@acme.test`, `member@acme.test` and `owner@globex.test`. Log in and call the API with the
token:

```bash
TOKEN=$(curl -s http://localhost:8080/realms/todo/protocol/openid-connect/token \
  -d grant_type=password -d client_id=todo-api \
  -d username=admin@acme.test -d password=changeme | jq -r .access_token)

curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/v1/tasks
```

In Swagger, the **Authorize** button does the same through the Keycloak login page and attaches
the token to every call. `GET /api/v1/auth/me` shows the identity and roles the API resolved.

With `DEBUG=true` (the `.env` default for local work) the API also accepts an
`X-Dev-Roles: admin,member` header as a shortcut that skips Keycloak. `DEBUG` is off unless you
set it, so a deployment without it requires a real bearer token and calls Bedrock instead of the
local LLM stub.

### What runs locally (AWS, simulated by floci)

| Production | Local (floci) | On host |
|---|---|---|
| Aurora (RDS Postgres) | `floci-rds-todo-aurora` | `localhost:5432` |
| ElastiCache (Redis) | `floci-valkey-todo-redis` (Valkey) | `localhost:6379` |
| ECR + SSM | floci ECR / SSM | via the `floci` AWS profile |
| Keycloak SSO | `todo-app-keycloak` (dev mode) | `localhost:8080` |

## API at a glance

| Context | Endpoints |
|---|---|
| `auth` | `GET /auth/me` (the caller's identity and roles) |
| `users` | `POST /users` (admin), `GET /users`, `GET /users/{id}`, `PATCH /users/{id}/role` (admin) |
| `tasks` | `POST /tasks`, `GET /tasks`, `GET /tasks/{id}`, `PATCH /tasks/{id}`, `POST /tasks/{id}/complete` |
| `ai` | `POST /ai/suggestions` (inline or `background: true`), `GET /ai/suggestions` |

All paths are under `/api/v1`. List endpoints are paginated with `limit` and `offset`.

## Architecture

```mermaid
flowchart TD
    API[presentation/api · FastAPI] --> ROOT
    CLI[presentation/cli · Typer] --> ROOT
    ROOT[core/container.py · ApplicationContainer] --> users & tasks & ai
    tasks -. users contract .-> users
    ai -. tasks contract .-> tasks
    users & tasks & ai --> shared[shared kernel]
    shared --> PG[(PostgreSQL)]
    shared --> REDIS[(Redis)]
    users --> KEYCLOAK[Keycloak SSO]
    ai --> BEDROCK[Amazon Bedrock]
```

Three rules hold everywhere, and each is enforced:

- **Layer direction and context isolation.** Contexts never import each other; the two cross-context
  reads go through contracts in `contexts/shared/contracts`, wired at the root container. Checked by `task check:architecture`
  (import-linter).
- **Every endpoint is authenticated.** The API verifies a Keycloak access token on each request,
  and admin operations require the `admin` realm role.
- **Quality gate.** `task check:quality` runs ruff, pyright, vulture, bandit and the test suite with a 97%
  coverage floor. CI also scans the dependencies and the production image (trivy).

The rationale for each decision is recorded in [`docs/adr/`](docs/adr/index.md).

<details>
<summary>Architecture overview page (docs site)</summary>

![Architecture overview page with the context and layer diagram](docs/assets/screenshots/docs-architecture.png)

</details>

<details>
<summary>Authentication page (docs site)</summary>

![Authentication page with the Keycloak login sequence diagram](docs/assets/screenshots/docs-authentication.png)

</details>

## Development

```bash
task test:unit            # unit tier, no Postgres or Docker needed
task test:integration     # repositories and the HTTP API, on SQLite
task check:all            # every gate: ruff, pyright, vulture, bandit, coverage, architecture
```

| Path | Purpose |
|---|---|
| `src/todo_app/contexts/` | Bounded contexts, each a `domain/application/infrastructure` slice plus `container.py` |
| `src/todo_app/core/` | Settings, root `ApplicationContainer`, logging, telemetry |
| `src/todo_app/presentation/` | `api/` (FastAPI) and `cli/` (Typer), which call application use cases only |
| `src/todo_app/scripts/` | One-shot operational entry points (the demo-data seeder) |
| `migrations/` | Atlas migrations |
| `tests/` | `unit/`, `integration/`, `architecture/` |
| `infra/` | Helm chart, GitOps registration, local datastores, Terraform and Terragrunt |
| `observability/` | OpenTelemetry collector config and Grafana dashboards |
| `docs/` | MkDocs site |
| `.harness/` | Guidance for AI agents (rules, skills, agents); `AGENTS.md` and `.claude/` link to it |

Console scripts installed by `uv`:

| Script | Purpose |
|---|---|
| `todo-api` | Serve the FastAPI app with uvicorn; `API_RELOAD=1` enables hot reload |
| `todo-cli` | Admin and operational CLI, e.g. `todo-cli tasks list` |
| `todo-seed` | One-shot demo-data seeder (runs as the `seed` init container) |

## Documentation

The full documentation (architecture, ADRs, development, operations, GitOps) is a MkDocs site:

```bash
task docs:serve     # → http://127.0.0.1:8001
```

<details>
<summary>Docs site home page</summary>

![Docs site home page](docs/assets/screenshots/docs-home.png)

</details>

The screenshots in this README are full-page Playwright captures. With the API and the docs site
running, `task docs:screenshots` regenerates them.

## Deployment

Pull-based via **Argo CD** on the [local-gitops](https://github.com/cjgalvisc96/local-gitops)
platform: the app ships its own Helm chart, datastores and GitOps registration, while the platform
stays generic. See [`infra/k8s/gitops/`](infra/k8s/gitops) and the
[GitOps Deployment](docs/operations/gitops.md) page.

## Tooling

uv · Python 3.14 · FastAPI · Typer · SQLAlchemy (asyncpg) · Redis · Keycloak · dependency-injector ·
Atlas ·
pytest · ruff · pyright · import-linter · Helm · Argo CD · Terraform/Terragrunt · floci ·
OpenTelemetry · MkDocs · Playwright (screenshots).
