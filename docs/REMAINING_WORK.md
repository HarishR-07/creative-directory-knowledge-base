# Remaining work and implementation order

This checklist is reconciled to repository commit `610979541941711c4fd8eec4d4128552118d1142` (local `master`, tracking `origin/main`). The dashboard and motion work is committed and pushed. Runtime verification is still blocked by unavailable package registries.

## Current implementation snapshot

- [x] Existing FastAPI API, relational models and seven sequential SQLite migrations (through `0007_source_research_metadata`; migration 0007 is not yet runtime-verified).
- [x] Seeded source, technology, industry and design-intelligence catalogues; draft records remain pending research/review.
- [x] Knowledge/source CRUD, review actions, JSON/CSV import, approved CSV export and manual text ingestion.
- [x] Provider-neutral approved-only retrieval and local test-vector path.
- [x] Local authentication/request-size/CSV-export safeguards and deployment checklist.
- [x] Read-only dashboard API projections for overview counts, catalogue records and ingestion jobs.
- [x] Next.js dashboard source for overview, knowledge editing/review, sources, catalogue browsing, import/export, jobs and search.
- [ ] Install frontend packages and create a lockfile after npm registry access returns; run TypeScript/build checks and verify with a running backend/browser.

## Stage A — Internal dashboard

- [x] Add live overview totals and category/review counts.
- [x] Browse knowledge, filter by status/category/search, open details, create and edit records.
- [x] Review pending items with approve/reject actions.
- [x] Browse/register sources; browse industry, colour, typography, layout, UX, accessibility, brand, motion, technology and example collections. Motion category/technology filters and audited review actions are implemented.
- [x] Import JSON/CSV, export approved CSV, monitor recorded jobs and test retrieval with category/industry/technology filters.
- [ ] Add source/version detail and structured edit/review support for catalogue-specific records that have no write API yet.
- [ ] Validate empty, loading, error, expired-session and responsive states in a real browser.
- [ ] Run frontend typecheck/build and dashboard-to-API integration checks once npm registry access is available.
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

- Node.js v24.18.1 and npm 11.16.0 are installed. The install attempt failed with `ENOTFOUND registry.npmjs.org`; no lockfile was generated and `next`/`tsc` are unavailable. Retry `npm install --no-audit --no-fund` from `frontend/` once DNS/network access is restored.
- Miniconda Python 3.14.10 is installed. `backend/.venv` exists, but `pip install -r requirements.txt` failed because `pypi.org` could not be resolved. Retry from `backend/` with `./.venv/Scripts/python.exe -m pip install -r requirements.txt`, then run the unittest suite. Do not use the existing ignored database file for migration checks; create a disposable SQLite file under `.data/`.
- After dependencies install, run an isolated migration/seed check from `backend/` in PowerShell: `New-Item -ItemType Directory -Force ../.data`; `$env:DATABASE_URL = "sqlite:///../.data/verification.sqlite"`; `./.venv/Scripts/python.exe -m alembic upgrade head`; `./.venv/Scripts/python.exe scripts/seed_catalogues.py` twice; then inspect table/row counts and verify the second seed reports zero new rows. Run `./.venv/Scripts/python.exe -m alembic downgrade 0006_semantic_retrieval` only against this disposable DB to check 0007 downgrade.
- The migration 0007 integration test is in `backend/tests/test_migration_0007.py`; it exercises upgrade, source/technology JSON metadata round-trip, and downgrade when Alembic/SQLAlchemy are installed.
- An ignored `backend/creative_directory.db` file exists but was not used or modified during this verification attempt. PostgreSQL/pgvector has not been provisioned or runtime-tested.
- No embedding/LLM provider credentials are configured. Paid provider calls are not needed for Stage A and remain off pending approval.
- Safe URL extraction depends on implementing and testing SSRF/redirect controls before any network fetch is enabled.
- Multi-user roles depend on a defined identity model and user ownership rules; the existing backend is single-admin.
