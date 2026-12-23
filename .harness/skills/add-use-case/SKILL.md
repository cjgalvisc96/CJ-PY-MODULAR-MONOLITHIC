---
name: add-use-case
description: >-
  Add a command (write) or query (read) use case to an existing bounded context, with its input
  and output dataclasses, constructor-injected ports, DI wiring, a FastAPI route, and
  tests.
---

# Skill: Add a Use Case

Use this to add behaviour to an **existing** context. A use case lives in the context's
`application/`, depends only on its `domain/`, and is exposed through the API. Follow
`.harness/rules/architecture.md` and `.harness/rules/coding-style.md`. The `tasks` context is the
reference.

## Command or query?

- **Command** (`application/commands.py`) — a **write**: it changes state (e.g.
  `CreateTaskCommand`).
- **Query** (`application/queries.py`) — a **read**: it returns data and changes nothing (e.g.
  `ListTasksQuery`). A list query returns a `Page[T]`
  (`contexts/shared/application/pagination.py`); the route serializes it with
  `PageResponse[T].from_page(...)`.

## Steps

### 1. Domain first, if the rules change

If the use case changes state the aggregate should own, add the behaviour (and its invariants) to
the entity in `domain/entities.py`, raising an exception from `domain/exceptions.py`. If it needs
new persistence, add the method to the port in `domain/repositories.py` and implement it in
`infrastructure/repositories.py`.

### 2. Write the use case

Add the input/output dataclasses it needs to `application/dto.py`, then one class with a single `execute`, its ports
injected through the constructor, and no database or web-framework concerns:

```python
class ArchiveTaskCommand:
    def __init__(self, repository: TaskRepository) -> None:
        self._repository = repository

    async def execute(self, task_id: UUID) -> TaskOutput: ...
```

### 3. Wire it

Register it as a provider in the context's `container.py`.

### 4. Expose it

Every route depends on `get_request_context` or `require_role(...)`. Add it in `presentation/api/v1/<context>/routers.py`: resolve the use case from the
container, open a Unit of Work, call it, and map input/output through `serializers.py`. A new kind
of domain exception gets its HTTP status in `presentation/api/errors.py`.

GET-by-id routes cache through `presentation/api/caching.py::cached(...)`; invalidate the entry in
the matching write routes. An admin or operational use case also gets a command in
`presentation/cli/commands/<context>.py`, calling the same class. One-shot jobs (e.g. seeding) are
standalone entry points in `todo_app/scripts/`, and they too go through use cases only.

### 5. Tests

- **Unit** (`tests/unit/<context>/`) — the use case against the in-memory fakes: happy path, edge
  cases, errors.
- **Integration** (`tests/integration/`) — the new route over real HTTP, and any new repository
  method.

## Verify

```bash
task check:all
```
