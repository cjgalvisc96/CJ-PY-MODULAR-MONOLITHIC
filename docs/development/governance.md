# Governance

Code quality and architectural integrity are enforced by tooling, not by review convention alone.
The pipelines below run via `task check:quality` and `task check:architecture` and gate every
change.

## Tooling

| Tool | Role | Configuration |
|------|------|---------------|
| **ruff** | Linting and import sorting (`ruff.lint.isort`); line length 100 | `pyproject.toml` |
| **pyright** | Static type checking | `pyproject.toml` |
| **vulture** | Dead-code detection | `pyproject.toml` |
| **bandit** | Insecure Python code (injection, weak crypto, unsafe calls) | `task check:sast` |
| **trivy** | Known vulnerabilities, secrets and misconfiguration; also on the production image | `task check:security`, `task check:image` |
| **atlas** | Every model change has its migration | `task atlas:check` |
| **Renovate** | Keeps the pinned versions up to date | `renovate.json` |
| **import-linter** | Architectural boundary enforcement (layers + context isolation) | `pyproject.toml` |
| **pytest** | Test execution + coverage gate (≥ 97%) | see [Testing](testing.md) |

Dependencies are managed with **uv** and grouped into `dev`, `test` and `docs` in
`pyproject.toml`.

## Quality gate

```bash
task check:quality
```

Runs ruff, pyright, vulture and bandit, and enforces the coverage gate. Code style expectations:

- **Line length 100**, ruff-formatted, imports sorted by `ruff.lint.isort`.
- **Type hints** on public functions; pyright must pass with no new errors.
- **No dead code** — vulture must not flag unreferenced code.
- **SOLID, DRY, KISS, YAGNI** — abstraction is added to solve a present problem, never a
  hypothetical one. Overengineering and unnecessary indirection are treated as defects.

## Architecture gate

```bash
task check:architecture
```

Runs the `import-linter` contracts (also exercised by `tests/architecture/`). The contracts encode
the system's hard rules:

- **Layered contract (per context)** — `domain` cannot import `application` or `infrastructure`;
  `application` cannot import `infrastructure`. Dependencies point inward only. See
  [Layering](../architecture/layering.md).
- **Independence contract (between contexts)** — `users`, `tasks`, and `ai` cannot import each
  other's internals. Only the `shared` kernel is a permitted common dependency. Cross-context
  access goes through the contracts in `contexts/shared/contracts/`, wired at the root. See
  [Bounded Contexts](../architecture/bounded-contexts.md).
- **Presentation contract** — `presentation` may import `application` but not a context's
  `infrastructure` or DB models, and only `presentation` may import FastAPI. Serializers depend on
  **DTOs, not DB models**.
- **The `container.py` exception** — only `container.py` modules may import across all three layers
  of a context. This is the single, explicit exception to the layered contract.

Because these contracts are machine-checked on every run, the boundaries cannot silently erode as
the codebase grows — which is exactly the failure mode a modular monolith is most prone to.

## CI

CI runs the same gates a developer runs locally, each as its own job on GitHub, plus the ones that
need Docker (`check:security`, `check:image`, `atlas:check`) and the documentation build. A change must pass
`task check:all` to merge. The agent harness documents this as the `quality-gate` command
(`.harness/commands/quality-gate.md`).
