# Remaining work and implementation order

This checklist is based on the checked-out `main` snapshot at `fefa70a` and the current repository files. Stage A items below describe the dashboard work in this branch, which is still being validated and has not been pushed.

## Current implementation snapshot

- [x] Existing FastAPI API, relational models and six SQLite migrations.
- [x] Seeded source, technology, industry and design-intelligence catalogues; draft records remain pending research/review.
- [x] Knowledge/source CRUD, review actions, JSON/CSV import, approved CSV export and manual text ingestion.
- [x] Provider-neutral approved-only retrieval and local test-vector path.
- [x] Local authentication/request-size/CSV-export safeguards and deployment checklist.
- [x] Read-only dashboard API projections for overview counts, catalogue records and ingestion jobs.
- [x] Next.js dashboard source for overview, knowledge editing/review, sources, catalogue browsing, import/export, jobs and search.
- [ ] Install frontend packages, generate lockfile, run TypeScript/build checks, and verify with a running backend/browser.

## Stage A — Internal dashboard

- [x] Add live overview totals and category/review counts.
- [x] Browse knowledge, filter by status/category/search, open details, create and edit records.
- [x] Review pending items with approve/reject actions.
- [x] Browse/register sources; browse industry, colour, typography, layout, UX, accessibility, brand, motion, technology and example collections.
- [x] Import JSON/CSV, export approved CSV, monitor recorded jobs and test retrieval with category/industry/technology filters.
- [ ] Add source/version detail and structured edit/review support for catalogue-specific records that have no write API yet.
- [ ] Validate empty, loading, error, expired-session and responsive states in a real browser.
- [ ] Run frontend typecheck/build and dashboard-to-API integration checks once npm registry access is available.
- [ ] Consider URL-based detail routes and paginated knowledge browsing after usability review.

## Stage B — Knowledge quality and research

- [ ] Review all 51 design-intelligence drafts against cited primary sources; preserve evidence type, limitations, confidence and pending/approved status.
- [ ] Research all 20 technologies using official docs/repositories, including licence terms, compatibility, performance, accessibility, complexity, alternatives and verification date.
- [ ] Add contextual comparisons for 3D, motion, static media and CSS approaches; do not generalize beyond source evidence.
- [ ] Research the ten industry profiles with citations and business-context caveats.
- [ ] Create reviewed color palettes, typography pairings and design examples only when their source/provenance is verified.
- [ ] Add a repeatable source review and claim approval checklist.

## Stage C — Safe automated ingestion

- [ ] Implement HTTP(S)-only URL validation, DNS/IP private-network blocking, safe redirect validation, timeout and response-size/content-type limits.
- [ ] Extract permitted HTML/document text and metadata while preserving source version/hash and retrieval provenance.
- [ ] Add retries/failure states and idempotent job processing.
- [ ] Add duplicate/conflict review UX and version comparison.
- [ ] Add provider-neutral structured classification/draft generation; drafts stay pending review.
- [ ] Before any commercial AI integration, present provider, current pricing, assumptions, data terms and free/local alternatives for approval.

## Stage D — PostgreSQL, pgvector and retrieval evaluation

- [ ] Use a local PostgreSQL/pgvector instance; hosted service is not required for validation.
- [ ] Run a clean migration chain and verify constraints, JSON, vector extension/storage, writes, similarity query, hybrid query, rollback and concurrent reads.
- [ ] Add an embedding provider adapter only after cost/data-handling approval; keep mock/local deterministic providers for tests.
- [ ] Add a sourced expected-result evaluation set, run it against actual retrieval, and report measured precision/recall/rank metrics.
- [ ] Return source metadata and explain retrieval mode/scores consistently.

## Stage E — Security and multi-user support

- [ ] Add login rate limiting with a deployment-appropriate shared store or trusted proxy limit.
- [ ] Introduce owner, editor/researcher and reviewer roles with least-privilege route checks.
- [ ] Define user ownership/data isolation before allowing multiple organizations or tenants.
- [ ] Test authentication, authorization, session expiry, CSRF/origin controls, CORS, imports, audit records and denial cases end-to-end.
- [ ] Review audit retention, secret rotation, backups, restore and incident response.

## Stage F — Deployment preparation

- [ ] Keep local and production settings explicit and fail startup when required production settings are missing or unsafe.
- [ ] Document backend/frontend build and deployment, migrations, TLS/domain/CORS, health checks, logs, monitoring, backups and restore.
- [ ] Compare current low-cost hosting options, monthly cost assumptions, limits and alternatives before selecting anything.
- [ ] Do not create paid services, purchase a domain or deploy publicly without explicit approval.

## Dependencies and blockers

- Node.js is installed and meets the official Next.js minimum (20.9+). The current sandbox cannot resolve `registry.npmjs.org`; this blocks package installation, lockfile creation and frontend compilation.
- The project virtual environment and SQLite database are available. PostgreSQL/pgvector has not been provisioned or runtime-tested.
- No embedding/LLM provider credentials are configured. Paid provider calls are not needed for Stage A and remain off pending approval.
- Safe URL extraction depends on implementing and testing SSRF/redirect controls before any network fetch is enabled.
- Multi-user roles depend on a defined identity model and user ownership rules; the existing backend is single-admin.
