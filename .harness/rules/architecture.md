# Rule: Architecture

These are hard rules. They are enforced by `import-linter` (`task check:architecture`) and
`tests/architecture/`. Do not weaken a contract to make a change pass — fix the change.

## Dependency direction

Within every bounded context under `src/todo_app/contexts/`:

```
domain ← application ← infrastructure   (imports point inward, never reversed)
```

- `domain` is pure Python: entities, value objects, events, errors and repository/port
  **interfaces**. No database driver, no Pydantic, no framework imports.
- `application` depends only on `domain`. One class per use case, dependencies injected through
  the constructor, plain dataclasses as input and output.
- `infrastructure` implements the domain ports: SQLAlchemy models and repositories, and external
  adapters (Keycloak for `users`, Bedrock for `ai`).

## Keep it simple

- Each layer is a folder with **one file per kind of thing**: `domain/{entities,events,exceptions,
  repositories}.py`, `application/{dto,commands,queries}.py`, `infrastructure/{models,
  repositories}.py`. Ports that are not repositories go in `domain/ports.py`, domain services in
  `domain/services.py`, and each external adapter in its own `infrastructure/` file.
  No folder or file per class, and no re-exporting `__init__.py`: import from the module that
  defines the name. Split a file by aggregate only when it grows past a few hundred lines.
- Aggregate ids are typed UUIDs (`TaskId`, `UserId`) built on the shared `EntityId`.
- Do not add a layer, base class, port or setting until something needs it.

## Only `container.py` crosses layers

A context's `container.py` is the **only** module permitted to import across its layers: it
binds each port to its adapter.

## Context isolation

- Bounded contexts must **not** import each other. `shared` is the only common kernel, and it
  never imports a bounded context.
- Contexts communicate **only through contracts** in `contexts/shared/contracts/<context>.py`:
  frozen dataclass **messages** and one `Protocol` **service** per context — the equivalent of a
  `.proto` file. Contracts contain no logic and import no layer.
- The owning context implements its contract (`application/service.py`) and exposes it in its
  container. A consumer takes the contract type in its constructor; `core/container.py` passes
  the provider's implementation in.
- Messages carry ids and plain values — never an entity, a database model or a DTO of another
  context.
- The edges are `tasks → users` and `ai → tasks`, both read-only and one-way. A `Task` references
  its owner by an opaque `OwnerId`, never a `User`.

## Presentation purity

- FastAPI is imported in `presentation/` **only** — never in `contexts/` or `core/`.
- Route handlers and CLI commands call the *same* use cases through the same
  `ApplicationContainer` — no business logic in them.
- Each handler opens one Unit of Work (`container.shared.unit_of_work().begin()`) around the use
  case call.
- **Request/response models map to/from application dataclasses, never to database models.**
- Domain exceptions are translated to HTTP in one place: `presentation/api/errors.py` (status
  mapping) and `presentation/api/error_handlers.py` (framework hook).

## Authentication is Keycloak, authorization is roles

- Every API endpoint resolves the caller through the `get_request_context` dependency. It knows only
  the `AuthService` contract (`contexts/shared/contracts/users.py`); the `users` context implements it
  by verifying a Keycloak access token (`users/infrastructure/keycloak.py`).
- Authorization is by realm role via `require_role(...)`. Both raise domain errors, never
  `HTTPException`. The data model is single-tenant
  (ADR-0008): there is no `tenant_id` and no Row-Level Security.

## AI behind a port

- The `ai` context depends on the `LlmClient` port. `boto3`/Bedrock appears **only** in
  `ai/infrastructure/llm.py`. Never call Bedrock from domain or application code, or from another
  context.

## Least-privilege IAM via IRSA

- One scoped IAM role per workload, bound via IRSA: API pod, AI pod (`bedrock:InvokeModel` on
  specific ARNs), DB-init Job (DDL + secret read, no data access), EventBridge publisher
  (publish-only). No shared or account-wide role.

See `docs/architecture/` for the full narrative and `docs/adr/` for the rationale behind each rule.
