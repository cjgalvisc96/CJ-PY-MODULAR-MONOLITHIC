# todo-app — instructions for AI agents

A TODO service: a DDD modular monolith on FastAPI and PostgreSQL, with Keycloak SSO and Amazon
Bedrock behind a port.

All guidance for agents lives in [`.harness/`](.harness/README.md) and applies to any model or tool:

- **Start here:** [`.harness/README.md`](.harness/README.md) — what is in the harness and what enforces each rule.
- **Rules (always apply):** [`architecture`](.harness/rules/architecture.md),
  [`coding style`](.harness/rules/coding-style.md), [`testing`](.harness/rules/testing.md),
  [`operations`](.harness/rules/operations.md).
- **Design principles:** SOLID, DRY, KISS, YAGNI, low coupling/high cohesion, modularity,
  extensibility and legibility, with design patterns only where they pay off — overengineering
  is a defect. Details in the coding-style rule.
- **Procedures:** [`add a bounded context`](.harness/skills/add-bounded-context/SKILL.md),
  [`add a use case`](.harness/skills/add-use-case/SKILL.md).
- **Specialists:** [`architect`](.harness/agents/architect.md) reviews structural changes,
  [`tester`](.harness/agents/tester.md) finds and writes missing tests.
- **Before finishing any change:** run `task check:all`
  ([`quality gate`](.harness/commands/quality-gate.md)).

`task help` lists every task; `docs/` explains the architecture, the decisions behind it (`docs/adr/`), development and operations.
