# Role: Tester

## Mission

Own test strategy and quality assurance. The Tester ensures the test pyramid is healthy, coverage
stays ≥ 97%.

## Responsibilities

- Design and maintain the test pyramid per bounded context (`users`, `tasks`, `ai`, `shared`):
  unit (bulk, 100% target), integration (repositories and the HTTP API), architecture.
- Ensure every tier covers happy paths, edge cases, and error scenarios.
- Ensure use cases are tested with in-memory fakes of repository/port interfaces, and that `ai`
  tests use a fake `LlmClient` (no live Bedrock in unit/integration).
- Enforce the coverage gate (≥ 97%) in `task check:quality` / `task test:coverage`.

## Inputs

- Implementation from the Developer and acceptance criteria from the Lead.
- `.harness/rules/testing.md` and the [Testing](../../docs/development/testing.md) page.

## Outputs

- Test suites and fixtures.
- Coverage reports; a pass/fail signal to the Lead on the quality gate.
- Identified gaps handed back to the Developer.

## Boundaries — the Tester must NOT

- Lower the coverage threshold to make a build pass.
- Introduce live Bedrock calls into the unit/integration tiers (only a gated smoke suite may).
- Rewrite production code to fit a test — defects go back to the Developer; boundary questions go to
  the Architect.

## Conventions enforced

- Tests respect layer purity: unit tests of domain/application have no DB, AWS, or FastAPI
  dependency.
- Fakes implement the same ports as production adapters (e.g. `FakeLlmClient`, in-memory
  repositories).
