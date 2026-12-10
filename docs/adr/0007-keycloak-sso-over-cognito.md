# ADR-0007: Keycloak SSO over AWS Cognito as the identity provider

## Status

Accepted. Supersedes [ADR-0002](0002-cognito-over-keycloak.md).

## Context

[ADR-0002](0002-cognito-over-keycloak.md) chose AWS Cognito to avoid operating an identity
provider. In practice that choice had two costs:

- **Nothing ran locally.** floci cannot emulate Cognito, so the local stack and the lab had no real
  identity provider. Every non-production environment authenticated through a debug
  header, and the token-verification path was only ever exercised by unit tests.
- **Claims needed custom code.** Putting custom claims and roles into the token required a
  pre-token-generation Lambda, with its own IAM role, packaging and deployment.

The application also needs single sign-on with the rest of the organisation's tooling, which is
standard OIDC rather than an AWS-specific service.

## Decision

Use **Keycloak** as the single source of truth for authentication and SSO, replacing Cognito.

- One realm (`todo`) serves the whole application. Roles are realm roles (`admin`, `member`),
  delivered in `realm_access.roles`.
- The realm is defined as code in `infra/k8s/dependencies/base/keycloak/todo-realm.json` and
  imported by both docker-compose and the lab's `dependencies` kustomization.
- The API only verifies tokens (JWKS fetch + cache, issuer and audience checks) in
  `users/infrastructure/auth/keycloak.py`. It is a public-client resource server and holds no
  client secret.
- The Cognito Terraform module, its pre-token Lambda and the Cognito client secret in Secrets
  Manager are removed.

## Consequences

- **Positive — the same identity provider everywhere.** Local, lab and production all issue real
  tokens, so authentication can be tested end to end.
- **Positive — claims are configuration.** Realm roles and mappers replace the Lambda; there is no
  custom code between the user record and the token.
- **Positive — no AWS coupling for identity.** The API depends on OIDC and an issuer URL.
- **Negative — an identity provider to operate.** Keycloak is a stateful service that needs its own
  database, upgrades, availability and backups. The deployment in this repository is dev mode
  (embedded database, demo users) and is not production-grade; production points `KEYCLOAK_*` at a
  properly operated Keycloak.
- **Negative — realm drift.** A production realm must be given the same client and roles as the
  realm file; nothing in this repository enforces that yet.
