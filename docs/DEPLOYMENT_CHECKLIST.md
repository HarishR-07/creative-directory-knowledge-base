# Deployment readiness checklist

This is a preparation checklist, not a deployment instruction. No hosting or paid service is configured by this repository.

## Before any public deployment

- [ ] Choose a host and review its current costs, data location, backups, and access controls before creating resources.
- [ ] Configure `APP_ENV=production`; this disables FastAPI interactive docs and the OpenAPI endpoint.
- [ ] Configure the frontend's `BACKEND_API_URL` as a private backend origin; serve the frontend over HTTPS so its HTTP-only admin cookie is secure.
- [ ] Keep frontend/backend origins constrained to the intended deployment and verify same-origin checks through the actual reverse proxy.
- [ ] Store a unique JWT secret with at least 32 UTF-8 bytes in a managed secret store. Never reuse `.env.example` values or commit `.env`.
- [ ] Set the admin username and a properly generated Argon2 password hash. Set the access token lifetime to 5–60 minutes.
- [ ] Put the service behind HTTPS and a trusted reverse proxy. Configure proxy-level login rate limiting; the application does not yet have a distributed limiter.
- [ ] Restrict inbound network access and use database credentials with only the privileges the application needs.
- [ ] Provision PostgreSQL with pgvector enabled, then run the migration chain and `alembic check` against that exact service. The PostgreSQL path has not yet been runtime-tested.
- [ ] Back up the database and perform a restore exercise before storing important curated data.
- [ ] Keep URL/document fetching disabled until SSRF, DNS rebinding, redirect, timeout, response-size, and content-type controls are implemented and tested.
- [ ] Keep LLM and embedding providers unset until their data-handling terms and current expected costs are reviewed and approved.
- [ ] Run the automated tests, dependency review, import/export abuse checks, and authentication review against the deployment configuration.
- [ ] Review audit-log access/retention and establish a process for rotating secrets and responding to compromised credentials.

## Current safeguards and limits

The API requires configured bearer authentication for administrative routes, rejects weak/unconfigured JWT secrets, caps request bodies at 2 MB, and neutralizes spreadsheet formula prefixes during CSV export. API docs are disabled in production mode. Login rate limiting, multi-user authorization, MFA, account recovery, production PostgreSQL validation, TLS/proxy configuration, and a formal security review remain incomplete.
