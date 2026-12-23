---
name: add-bounded-context
description: >-
  Add a new bounded context as a full vertical slice (domain → application → infrastructure →
  container.py), register it in the root ApplicationContainer, add the import-linter contracts,
  expose it through the FastAPI API, and write its tests.
---

# Skill: Add a Bounded Context

Use this when introducing a new top-level domain (a peer to `tasks`). A context owns a **full
vertical slice** and must obey `.harness/rules/architecture.md`. The `tasks` context is the
reference implementation — mirror it.

## When NOT to use this

If the capability belongs inside an existing context, add a use case instead (`add-use-case`
skill). A new context is justified only by a genuinely separate domain.

## Steps

### 1. Scaffold the slice

Create `src/todo_app/contexts/<name>/`, one folder per layer and one file per kind of
thing (every folder has an empty `__init__.py`):

```
contexts/<name>/
├── domain/
│   ├── entities.py       # the aggregate and its id (<Name>Id)
│   ├── events.py
│   ├── exceptions.py
│   └── repositories.py   # the repository port
├── application/
│   ├── dto.py            # use-case inputs and outputs
│   ├── commands.py       # one class per write use case
│   └── queries.py        # one class per read use case
├── infrastructure/
│   ├── models.py         # SQLAlchemy models
│   └── repositories.py   # the PostgreSQL repository
└── container.py          # <Name>Container: binds the port to the repository
```

### 2. Build inside-out

1. **`domain/`** — pure Python: the aggregate, its id, its errors and the repository interface.
2. **`application/`** — use cases that depend only on the domain interfaces.
3. **`infrastructure/`** — a SQLAlchemy model extending the shared `BaseModel`
   (`contexts/shared/infrastructure/database.py`: id, audit columns, soft delete) and the
   repository, which works on `current_session()`.

### 3. Schema

`task atlas:diff NAME=add_<name>` generates the SQL migration from the new model; review it
before committing. (To hand-write one instead: `task atlas:new`, then `task atlas:hash`.)

### 4. Register the container

`core/container.py`:

```python
<name> = providers.Container(<Name>Container, shared=shared)
```

### 4b. Contracts with other contexts

Contexts never import each other; they talk through `contexts/shared/contracts/`.

- **To offer something to other contexts**: write `contexts/shared/contracts/<name>.py` (frozen
  dataclass messages + a `<Name>Service` Protocol), implement it in
  `contexts/<name>/application/service.py`, and expose it as a provider in the container. Mirror
  `contracts/tasks.py` and `tasks/application/service.py`.
- **To use another context**: take its contract type in the use case's constructor and pass the
  implementation in from `core/container.py`:

```python
<name> = providers.Container(<Name>Container, shared=shared, task_service=tasks.task_service)
```

  The consuming container declares it as `task_service = providers.Dependency()`.
- **If two contexts need each other**, the first one is declared before the second exists, so
  connect the way back in `build_container`:
  `container.tasks.<name>_service.override(container.<name>.<name>_service)`. Prefer a domain
  event or moving the rule first: two-way calls usually mean the boundary is misplaced.

`tests/integration/test_contracts.py` tests each implementation.

### 5. Extend the import-linter contracts (`pyproject.toml`)

- add a **layers** contract for the new context;
- add the context to the **domain purity**, **shared kernel** and **presentation** contracts;
- add the context to the **independence** contract.

### 6. Presentation

Add `presentation/api/v1/<name>/{serializers.py,routers.py}` and register it in
`presentation/api/app.py`.

### 7. Tests

- `tests/unit/<name>/` — domain and use cases with in-memory fakes (add them to
  `tests/support/fakes.py`).
- `tests/integration/` — the repository and the API routes.

## Verify

```bash
task check:all
```
