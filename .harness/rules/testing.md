# Rule: Testing

Enforced via `task test:coverage` (part of `task check:all`).

## Coverage gate

- Overall coverage must be **≥ 97%** (`fail_under` in `pyproject.toml`).
- A change that drops coverage below the threshold fails the gate. Do not lower the threshold to
  pass.

## Test tiers

- **Unit** (`tests/unit/`) — the bulk. Domain logic and use cases, exercised against the
  **in-memory fakes** in `tests/support/fakes.py`, plus route handlers called directly with
  `tests/support/api_fakes.py`. No database, no AWS SDK, no running app.
- **Integration** (`tests/integration/`) — real repositories and the real HTTP API against a
  throwaway SQLite database (the `container` fixture in `tests/conftest.py`). No running service
  needed.
- **Architecture** (`tests/architecture/`) — the `import-linter` contracts, and the harness: every
  task, link and skill it names must exist.

The `ai` context is tested with a **fake `LlmClient`**: no tier calls Bedrock.

Every tier covers happy paths, edge cases, and error scenarios.

## When adding code

- Add tests in the same change as the code.
- A new use case ships with unit tests (happy/edge/error) using fakes; a new repository ships with
  an integration test; a new route ships with an API test in `tests/integration/`.
- Tests run in parallel and in random order — never depend on test ordering or shared state.
