# Rule: Operations

What keeps the service safe to run. The pages under `docs/operations/` explain how to operate it.

- **Secrets** stay out of the repository and the logs: Secrets Manager or SSM in the cloud, `.env`
  locally. `.env` is git-ignored and `.env.example` holds local-only values. Never print or commit
  the contents of `.env`.
- **Schema changes** always ship as a new migration (`task atlas:diff`, checked by
  `task atlas:check`). Never edit a migration that has been applied, and never run migrations inside
  the API process: they run in the DB-init Job, or in the `atlas` container locally, before the API
  starts.
- **`/health`** tells the truth: it checks every dependency the service cannot work without and
  answers `503` when one is down. It is public, so causes go to the logs, not the response.
- **Telemetry** is wired at the edges (`core/telemetry.py`, `presentation/api/main.py`), never in
  domain or application code: a request, with its database, Redis and Bedrock calls, is one trace.
  Log identifiers through `extra=`, and no personal data.
- **Authentication fails closed.** Never disable or weaken it to work around an availability problem.
- **IAM**: one least-privilege IRSA role per workload. Never broaden a role to make something work.
- **Images**: production runs as a non-root user, without development dependencies. Versions are
  pinned; Renovate updates them.
- **Infrastructure** changes pass `task terraform:fmt`, `task terraform:validate` and
  `task terraform:trivy`. The local stack mirrors the cloud through floci.
- **Tasks**: `Taskfile.yml` is the single entry point, and CI (`.github/workflows/ci.yml`,
  `.gitea/workflows/ci-cd.yml`) runs the same targets. A new check is a task first.
