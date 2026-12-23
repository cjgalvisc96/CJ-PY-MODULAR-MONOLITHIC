# Bounded Contexts

The application is partitioned into four bounded contexts under `src/todo_app/contexts/`. Each is a
self-contained vertical slice and owns its entire stack from domain logic to persistence.

| Context  | Responsibility | Notable ports / adapters |
|----------|----------------|--------------------------|
| `shared` | Cross-cutting kernel: base model, value objects (`Email`, `EntityId`), domain events, DB session, Unit of Work, Redis cache | `infrastructure/{database,cache,event_bus}.py`; `contracts/` |
| `users`  | Identity, authentication, authorization | `UserRepository` port; Keycloak JWT/JWKS integration in `infrastructure/keycloak.py` |
| `tasks`  | Core TODO domain — the `Task` aggregate, status, due dates | `TaskRepository` port |
| `ai`     | Bedrock-backed AI interactions (e.g. task suggestions) | `LlmClient` port; Bedrock adapter |

## What "owns its vertical slice" means

Every context has the same internal shape:

```
contexts/<name>/
├── domain/           # entities.py, events.py, exceptions.py, repositories.py (ports.py, services.py)
├── application/      # dto.py, commands.py (writes), queries.py (reads), service.py (its contract)
├── infrastructure/   # models.py, repositories.py, external adapters (keycloak.py, llm.py)
└── container.py      # the context's composition root (e.g. UsersContainer)
```

There is one file per kind of thing, not one per class; a file is split by aggregate only when it
grows past a few hundred lines.

`shared` is the kernel and skips a heavy `application/` layer — it provides reusable domain
primitives and infrastructure (DB session, Unit of Work, cache) that the other contexts build on.

## Isolation rules

The contexts are isolated by hard rules, enforced by `import-linter` (see [Layering](layering.md)
and [Governance](../development/governance.md)):

- **No context imports another context's internals.** `tasks` may not `import` from
  `users.domain` or `users.infrastructure`, and so on. The kernel (`shared`) is the only context
  every other context may depend on.
- **Cross-context access goes through contracts**, not direct imports. `contexts/shared/contracts/`
  holds one module per context: frozen dataclass messages and a service `Protocol`, like a `.proto`
  file. The owning context implements it; the wiring happens at the root.
- **Wiring is explicit and reviewable.** Coupling between contexts is visible at the
  `ApplicationContainer`, never hidden inside a flat container or a stray import.

## Cross-context contracts

Two cross-context dependencies exist, both flowing one direction and both read-only:

```mermaid
flowchart LR
    AI["ai<br/>GenerateTaskSuggestionCommand"] -- "TaskService contract" --> TASKS["tasks<br/>read side"]
    TASKS["tasks"] -- "UserService contract" --> USERS["users<br/>read side"]
```

- **`tasks → users`** — `CreateTaskCommand` checks that the owner is an active user through
  `UserService` (`contracts/users.py`), implemented by `users/application/service.py`. A `Task`
  carries an opaque `OwnerId`, not a `User`, to preserve isolation.
- **`ai → tasks`** — `GenerateTaskSuggestionCommand` reads the owner's tasks through `TaskService`
  (`contracts/tasks.py`), implemented by `tasks/application/service.py`.

These are uni-directional: there is no `users → tasks` or `tasks → ai` edge. The dependency graph
between contexts is acyclic.

## Wired at the root `ApplicationContainer`

Each context exposes its own container (`SharedContainer`, `UsersContainer`, `TasksContainer`,
`AiContainer`), independently instantiable and testable. `core/container.py` composes them and
passes each consumer the provider's contract implementation:

```python
# core/container.py
class ApplicationContainer(containers.DeclarativeContainer):
    config = providers.Configuration()

    shared = providers.Container(SharedContainer, config=config)
    users = providers.Container(UsersContainer, config=config, shared=shared)
    tasks = providers.Container(TasksContainer, shared=shared, user_service=users.user_service)
    ai = providers.Container(AiContainer, config=config, task_service=tasks.task_service)
```

The ordering encodes the dependency graph: `users` before `tasks` (because `tasks → users`),
`tasks` before `ai` (because `ai → tasks`). A unit test asserts the cross-context bindings. The rationale for this two-tier composition is recorded in
[ADR-0001](../adr/0001-per-context-di-containers.md), and for the contracts in
[ADR-0009](../adr/0009-contracts-between-contexts.md).

## Presentation and CLI consume contexts the same way

Both `presentation/api/` and `presentation/cli/` resolve use cases from the same
`ApplicationContainer`. A router and a CLI command invoke the *identical* command/query class —
business logic is never duplicated across channels.
