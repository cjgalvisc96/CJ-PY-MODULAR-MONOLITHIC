# Authentication

Identity comes from **Keycloak SSO**. The API never sees passwords: it only verifies the access
tokens Keycloak issues and reads the caller's roles from them.

```mermaid
sequenceDiagram
    autonumber
    participant Client
    participant Keycloak as Keycloak SSO<br/>(todo realm)
    participant API as FastAPI<br/>(dependencies.py)

    Client->>Keycloak: Log in (authorization code + PKCE)
    Keycloak-->>Client: Access token (JWT) with realm roles
    Client->>API: Request + Bearer token
    API->>Keycloak: Fetch realm signing keys (cached)
    API->>API: Verify signature, issuer, audience
    API-->>Client: Response (401 invalid token, 403 missing role)
```

## The realm

One Keycloak realm (`todo`) serves the whole application. It is defined as code in
`infra/k8s/dependencies/base/keycloak/todo-realm.json`:

- the public client `todo-api` (authorization code with PKCE; an audience mapper sets `aud`),
- the realm roles `admin` and `member`,
- three demo users for local work (password `changeme`).

## In the API

- `users/infrastructure/keycloak.py` verifies the JWT (JWKS fetch + cache, issuer and audience
  checks) and returns a `Principal`: the subject and the roles from `realm_access.roles`. It
  implements the `AuthService` contract, which is all the API knows about it.
- `presentation/api/dependencies.py` turns that into a `RequestContext` (`user_id`, `roles`).
  `require_role("admin")` guards the admin-only endpoints. Without valid credentials the answer is
  `401` with `WWW-Authenticate: Bearer`; without the role, `403`.
- `GET /api/v1/auth/me` returns the identity the API resolved, which is the quickest way to check a
  token.

## Logging in from Swagger

The OpenAPI schema declares the Keycloak OAuth2 flow, so the **Authorize** button on `/docs` sends
you to the Keycloak login page and Swagger then attaches the token to every call. The documented
URLs are the browser-facing ones (`KEYCLOAK_ISSUER`, or `KEYCLOAK_URL` + realm when unset).

## Development shortcut

With `DEBUG=true` the API also accepts an `X-Dev-Roles: admin,member` header instead of a token.
It is ignored when `DEBUG` is off, which is the default.
