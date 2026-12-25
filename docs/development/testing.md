# Testing

The test suite is a **test pyramid**, applied per bounded context (`users`, `tasks`, `ai`,
`shared`). Every tier covers happy paths, edge cases, and error scenarios. It is run with `pytest`,
using `aiosqlite` as a lightweight in-process database for the integration tier.

```mermaid
flowchart TB
    INT["integration — real repositories + HTTP API<br/>on SQLite"]
    UNIT["unit — bulk<br/>domain + use cases + presentation, via in-memory fakes"]
    ARCH["architecture — import-linter<br/>layer + context boundary contracts"]
    UNIT --> INT
    ARCH -.enforces boundaries.-> UNIT
```

## The tiers

- **Unit** (`tests/unit/`) — the bulk of the suite, with a **100% coverage target** per context.
  Domain logic and use cases are tested in isolation against **in-memory fakes** of repository/port
  interfaces — no DB, no AWS, no FastAPI. The **presentation layer** (`tests/unit/presentation/`) is
  covered here too, by **calling route handlers, middleware and serializers directly** with fakes —
  no running app, HTTP client, or database. The `ai` context uses a **fake `LlmClient`**; there are
  **no live Bedrock calls** in this tier.
- **Integration** (`tests/integration/`) — the real repositories, each context's contract, and the real
  HTTP API (requests through the ASGI app), on a throwaway SQLite database.
- **Architecture** (`tests/architecture/`) — `import-linter`-backed tests asserting layer
  boundaries and context isolation, including the rule that only `container.py` may import across
  all three layers of a context. They also check that every task, link and skill the documentation
  and `.harness/` name exists. See [Governance](governance.md).

The whole suite is **Postgres- and Docker-free**, in CI too.

## Coverage gate

Overall coverage must be **≥ 97%**, enforced in `task check:quality` (and reported by
`task test:coverage`). Pull requests that drop coverage below the threshold fail the gate.

## Running tests

```bash
task test:unit            # unit tier (fast)
task test:coverage              # full run + coverage report (gate ≥ 97%)
task check:architecture   # architecture/import-linter contracts
```
