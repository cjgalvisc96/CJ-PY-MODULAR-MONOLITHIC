# Agent Harness

Everything an AI coding agent needs to work on this project lives in this folder, whichever
model or tool drives it. Nothing here is specific to one vendor:

```
.harness/
├── <role>/role.md   # the team: lead, developer, architect, tester, devops, sre
├── rules/           # always-on constraints: architecture, coding style, testing
├── skills/          # step-by-step procedures: add a bounded context, add a use case
└── commands/        # runnable workflows: the quality gate
```

Tool-specific folders only **link** here. `AGENTS.md` at the project root is the entry point
most tools read; `CLAUDE.md` and `.claude/{rules,skills,commands}` are symlinks into this
folder. To support another tool, add a link — do not copy the content.

This project uses a **harness engineering** approach: instead of a single assistant, work is carried
out by a small team of role-specialized agents, coordinated by a **Lead**. Each role has a charter
in its `role.md` defining its mission, responsibilities, inputs, outputs, and — importantly — its
**boundaries** (what it must not do).

## The team

| Role | File | Owns |
|------|------|------|
| **Lead** | [`lead/role.md`](lead/role.md) | Coordination, sequencing, final decisions |
| **Developer** | [`developer/role.md`](developer/role.md) | Implementation within the layering/context rules |
| **Architect** | [`architect/role.md`](architect/role.md) | DDD/architecture compliance, import-linter contracts |
| **Tester** | [`tester/role.md`](tester/role.md) | Test tiers, coverage |
| **DevOps** | [`devops/role.md`](devops/role.md) | Helm, Terraform/Terragrunt, migrations, CI |
| **SRE** | [`sre/role.md`](sre/role.md) | Observability, reliability, on-call |

## How to use the roles

1. **Start with the Lead.** The Lead reads the request, breaks it into tasks, and delegates to the
   relevant role(s). For a session's first prompt or a complex, high-impact change, the Lead may
   invoke deeper "think longer" reasoning; routine changes rely on project knowledge.
2. **Each role stays in its lane.** A role operates within its charter and respects its boundaries.
   When a task crosses a boundary (e.g. a Developer change that would alter an import-linter
   contract), the role hands off to the owner (here, the Architect) rather than reaching across.
3. **The Architect guards the boundaries.** Any change touching layer direction, context isolation,
   or the `container.py` exception goes through the Architect, who owns the import-linter contracts.
4. **The Tester gates correctness.** No change merges without the test tiers passing and coverage
   ≥ 97%.
5. **DevOps and SRE own the runtime.** Infrastructure (Helm/Terraform/IRSA), migrations and CI are
   DevOps; observability and reliability are SRE.

## Shared project conventions every role enforces

These are the non-negotiables that bind all roles:

- **Dependency direction**: `domain ← application ← infrastructure` — imports point inward, never
  reversed. Only a context's `container.py` may import across all three layers.
- **Context isolation**: bounded contexts never import each other's internals; `shared` is the only
  common kernel; contexts talk only through the contracts in `contexts/shared/contracts`, wired at
  the root `ApplicationContainer`.
- **Presentation purity**: FastAPI is imported in `presentation/` only; route handlers
  call `application/` use cases; serializers map to/from DTOs, never DB models.
- **Authentication**: every endpoint verifies a Keycloak access token; authorization is by realm
  role.
- **IAM**: one least-privilege IRSA role per workload.
- **Design principles**: SOLID, DRY, KISS, YAGNI, low coupling and high cohesion, modularity,
  extensibility, legibility and the established design patterns — without overengineering,
  which is a defect ([`rules/coding-style.md`](rules/coding-style.md)).

The rules are spelled out in [`rules/`](rules/), and the step-by-step procedures in
[`skills/`](skills/). [`commands/quality-gate.md`](commands/quality-gate.md) is the check every
change must pass.
