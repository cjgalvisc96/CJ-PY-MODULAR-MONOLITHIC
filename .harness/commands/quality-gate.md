# Command: quality-gate

Run the full pre-merge gate. This mirrors CI and must pass before any change is merged.

## Run

```bash
task check:all
```

## What it checks

| Step | Checks |
|------|--------|
| `task check:linter` | ruff: lint, import order, format (line length 100) |
| `task check:types` | pyright |
| `task check:deadcode` | vulture |
| `task test:coverage` | the test suite and the 97 % coverage gate |
| `task check:architecture` | `import-linter` contracts: layered dependency direction, context isolation, presentation purity |

## If it fails

- **Lint/type/dead-code** → fix the code; do not relax ruff/pyright/vulture config to pass.
- **Architecture contract** → the violation is a real boundary break. Fix the imports/structure
  rather than the contract; changing a contract is the Architect's decision and needs an ADR.
- **Coverage** → add the missing tests; do not lower the threshold.

Do not merge on a red gate.
