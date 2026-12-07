# Security plan

## Baseline

- Store secrets only in environment variables or an approved secret manager; `.env.example` contains placeholders only.
- Require signed, short-lived bearer tokens for all administrative API routes. Health, token login, and the stateless contrast calculator are the only unauthenticated API operations; none reads or changes stored knowledge.
- Refuse authentication unless the JWT secret has at least 32 UTF-8 bytes, the admin username/hash are configured, and token lifetime is within 5–60 minutes. Production mode disables interactive API docs/OpenAPI.
- Keep the administrator password as an Argon2 hash and the JWT signing key in environment variables. Do not use sample values from `.env.example` in a live environment.
- Configure HTTPS, a strong unique signing secret, secret rotation, backups, and network restrictions before deployment. Current MVP auth is a single administrator identity; multi-user accounts, recovery, MFA, and login rate limiting remain future hardening work.
- Cap HTTP request bodies at 2 MB, bound knowledge text fields, validate and normalize imports, and use parameterized database operations.
- Neutralize spreadsheet formula prefixes in approved CSV exports.
- The dashboard keeps the bearer token in an HTTP-only, same-site cookie and proxies API calls server-side. State-changing dashboard requests require same-origin `Origin` headers. This does not replace HTTPS or proxy-level rate limiting.
- Record audit events for source/knowledge creation, edits, facets, review decisions, ingestion, embeddings, imports, and exports.
- Stage 4 manual ingestion accepts admin-supplied text tied to a registered source; it does not issue network requests. Keep URL fetching disabled until SSRF protections are implemented and verified.
- Minimize personal data; protect backups and logs.
- Keep dependencies reviewed and pinned through the chosen package workflows.

## External content and SSRF

Treat fetched documents and webpages as untrusted data. Limit URL fetches to HTTP/HTTPS, reject private/loopback/link-local/reserved destinations, validate DNS and each redirect, enforce response/time limits and content-type/size limits, and never execute scripts or embedded active content. Retrieved text must not alter system instructions or authorization decisions.

## Knowledge integrity

Keep provenance and version history. AI drafts remain pending review. Embedding generation is limited to approved, relevant records. A visually attractive example is not automatically accessible, usable, performant, or licensed for reuse.

## Operational risks

Potential risks include unauthorized admin access, malicious import files, SSRF, prompt injection embedded in retrieved content, accidental secret commits, duplicate/stale facts, unlicensed reuse, and unexpected metered API costs. Address them before enabling external ingestion or deployment.

## Deployment gate

This repository is not production-ready. Authentication is single-admin and has no application-level login rate limiter. Require HTTPS and rate limiting at a trusted reverse proxy, use a managed secret store, configure database backups and least-privilege credentials, and run migration/security checks against the actual PostgreSQL/pgvector service before deployment. See `DEPLOYMENT_CHECKLIST.md`.
