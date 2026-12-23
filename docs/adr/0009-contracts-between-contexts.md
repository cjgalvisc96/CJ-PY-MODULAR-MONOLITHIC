# ADR-0009: Contracts between contexts, one file per kind of thing

## Status

Accepted. Refines how [ADR-0001](0001-per-context-di-containers.md) and
[ADR-0004](0004-ai-as-bounded-context.md) wire cross-context dependencies; the paths those records
mention (`core/di/`, `ai/infrastructure/bedrock/`) predate this one.

## Context

Each consumer declared its own port for the context it read from (`tasks` a `UserLookupPort`, `ai` a
`TaskReadPort`), and adapters in `core/di/adapters.py` satisfied them from the provider's repository.
The composition root therefore held mapping logic and imported domain types from two contexts, and
what a context offers to others was written down nowhere.

Inside a context, every class had its own module in its own folder, plus an `__init__.py` that
re-exported it. Most files held a few lines, and one use case touched half a dozen of them.

The [CJ-PY-TEMPLATES](https://github.com/cjgalvisc96/CJ-PY-TEMPLATES) template settles both points
for new services; this project follows it.

## Decision

- `contexts/shared/contracts/<context>.py` holds what a context offers to the others: frozen
  dataclass messages and one service `Protocol`. Contracts import no layer.
- The owning context implements its contract in `application/service.py`; `core/container.py` only
  passes that implementation to the consumers.
- A layer has one file per kind of thing (`entities.py`, `commands.py`, `models.py`, …) and no
  re-exporting `__init__.py`.
- FastAPI is imported in `presentation/` only.

Aggregate ids stay plain UUIDs. The template uses `<prefix>-<uuid>` strings, but changing them here
would break API clients and require rewriting every stored key.

## Consequences

- **Positive — the coupling is explicit.** What a context exposes is one short module, and the root
  container is wiring only. All of it is checked by import-linter and `tests/architecture/`.
- **Positive — less to open.** A context is about a dozen files instead of about fifty.
- **Negative — a shared vocabulary.** A contract is defined once by its provider, so a change to it
  can affect every consumer, where a consumer-owned port isolated each one.
