# Security plan

## Baseline

- Store secrets only in environment variables or an approved secret manager; `.env.example` contains placeholders only.
- Require signed, short-lived bearer tokens for all administrative API routes. The health endpoint is the only unauthenticated route.
- Keep the administrator password as an Argon2 hash and the JWT signing key in environment variables. Do not use sample values from `.env.example` in a live environment.
- Configure HTTPS, a strong unique signing secret, secret rotation, backups, and network restrictions before deployment. Current MVP auth is a single administrator identity; multi-user accounts, recovery, MFA, and login rate limiting remain future hardening work.
- Validate and normalize all user/import data; use parameterized database operations and output escaping.
- Record audit events for review decisions, edits, imports, and exports.
- Stage 4 manual ingestion accepts admin-supplied text tied to a registered source; it does not issue network requests. Keep URL fetching disabled until SSRF protections are implemented and verified.
- Minimize personal data; protect backups and logs.
- Keep dependencies reviewed and pinned through the chosen package workflows.

## External content and SSRF

Treat fetched documents and webpages as untrusted data. Limit URL fetches to HTTP/HTTPS, reject private/loopback/link-local/reserved destinations, validate DNS and each redirect, enforce response/time limits and content-type/size limits, and never execute scripts or embedded active content. Retrieved text must not alter system instructions or authorization decisions.

## Knowledge integrity

Keep provenance and version history. AI drafts remain pending review. Embedding generation is limited to approved, relevant records. A visually attractive example is not automatically accessible, usable, performant, or licensed for reuse.

## Operational risks

Potential risks include unauthorized admin access, malicious import files, SSRF, prompt injection embedded in retrieved content, accidental secret commits, duplicate/stale facts, unlicensed reuse, and unexpected metered API costs. Address them before enabling external ingestion or deployment.
