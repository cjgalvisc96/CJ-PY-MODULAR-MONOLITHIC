# ADR-0008: Single-tenant data model, no Row-Level Security

## Status

Accepted. Supersedes [ADR-0003](0003-rls-over-app-layer-tenancy.md).

## Context

[ADR-0003](0003-rls-over-app-layer-tenancy.md) made every table tenant-owned and enforced isolation
with PostgreSQL Row-Level Security. That put a `tenant_id` on every entity, DTO, event and
serializer, a per-transaction `set_config` in the Unit of Work, a request contextvar to carry the
tenant, a claim mapper in the identity provider, a policy file per table, and an isolation test
that needs a real Postgres. The application has one organisation's users and no requirement to
separate their data.

## Decision

Remove the tenancy layer. There is one shared data set.

- `tenant_id` is dropped from the schema (migration `20261210000000_remove_tenancy.sql`), the RLS
  policies are dropped, and user emails are unique globally.
- The Unit of Work only opens a transaction. `RequestContext` carries `user_id` and `roles`.
- Keycloak tokens carry roles only; authorization is the `admin` / `member` realm roles.

## Consequences

- **Positive — much less code.** Use cases take only their input, and the whole suite runs without
  Postgres.
- **Negative — no data isolation.** Every authenticated user can read every task and user. If the
  application ever serves more than one organisation, tenancy has to be reintroduced, and RLS as
  described in ADR-0003 remains the right way to do it.
