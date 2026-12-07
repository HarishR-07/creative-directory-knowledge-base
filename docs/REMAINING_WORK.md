# Remaining work and implementation order

This checklist was reverified from `deee000d6e2c74ce98d8eec4d4128552118d1142` on local `master`, which tracks `origin/main`. Backend tests, seven-migration SQLite upgrade/downgrade, seed idempotency, frontend typecheck, and production build passed. The HTTP/browser integration check remains unverified; see the current verification results below.

## Current implementation snapshot

- [x] Existing FastAPI API, relational models and seven sequential SQLite migrations (through `0007_source_research_metadata`; local upgrade/downgrade and schema check passed).
- [x] Seeded source, technology, industry and design-intelligence catalogues; draft records remain pending research/review.
- [x] Knowledge/source CRUD, review actions, JSON/CSV import, approved CSV export and manual text ingestion.
- [x] Provider-neutral approved-only retrieval and local test-vector path.
- [x] Local authentication/request-size/CSV-export safeguards and deployment checklist.
- [x] Read-only dashboard API projections for overview counts, catalogue records and ingestion jobs.
- [x] Next.js dashboard source for overview, knowledge editing/review, sources, catalogue browsing, import/export, jobs and search.
- [x] Install frontend packages, create `frontend/package-lock.json`, run actual TypeScript/build checks.
- [ ] Verify dashboard API proxy/login flows against a running local backend in HTTP/browser integration.

## Stage A — Internal dashboard

- [x] Add live overview totals and category/review counts.
- [x] Browse knowledge, filter by status/category/search, open details, create and edit records.
- [x] Review pending items with approve/reject actions.
- [x] Browse/register sources; browse industry, colour, typography, layout, UX, accessibility, brand, motion, technology and example collections. Motion category/technology filters and audited review actions are implemented.
- [x] Import JSON/CSV, export approved CSV, monitor recorded jobs and test retrieval with category/industry/technology filters.
- [ ] Add source/version detail and structured edit/review support for catalogue-specific records that have no write API yet.
- [ ] Validate empty, loading, error, expired-session and responsive states in a real browser.
- [x] Run frontend typecheck and production build with actual installed dependencies.
- [ ] Complete dashboard-to-API HTTP and browser integration; backend health did not respond during the local startup attempt.
- [ ] Consider URL-based detail routes and paginated knowledge browsing after usability review.

## Stage B — Knowledge quality and research

- [ ] Review all 61 design-intelligence drafts against cited primary sources; preserve evidence type, limitations, confidence and pending/approved status.
- [ ] Complete research for all 22 technology catalogue entries using official docs/repositories, including licence terms, compatibility, performance, accessibility, complexity, alternatives and verification date.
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

- Node.js v24.18.1/npm 11.16.0 frontend install succeeded; `frontend/package-lock.json` is committed with this verification work. `npm run typecheck` and `npm run build` pass. The Next build has a non-failing warning about the pre-existing user-level `C:\Users\HARISH\package-lock.json`; it was not changed.
- Miniconda Python 3.14.10 is installed. Backend requirements are installed in `backend/.venv`. Windows Application Control blocked the compiled SQLAlchemy extension, so SQLAlchemy was reinstalled at the same version with its pure-Python fallback; do not disable Application Control.
- Backend suite passed: 24 tests. Seven migrations upgraded on disposable SQLite, migration 0007 downgrade passed, `alembic check` found no drift, and seeding inserted (34, 22, 10, 10, 61) on the first run and zero on the second. The existing ignored `backend/creative_directory.db` was not used or modified.
- HTTP integration remains blocked: the local backend process did not answer `127.0.0.1:8010/health` within the startup wait window. No frontend proxy/login/API checks or browser testing are claimed. PostgreSQL/pgvector has not been provisioned or runtime-tested.
- The migration 0007 test is in `backend/tests/test_migration_0007.py` and passed as part of the full suite.
- No embedding/LLM provider credentials are configured. Paid provider calls are not needed for Stage A and remain off pending approval.
- Safe URL extraction depends on implementing and testing SSRF/redirect controls before any network fetch is enabled.
- Multi-user roles depend on a defined identity model and user ownership rules; the existing backend is single-admin.
