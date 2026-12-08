# Creative Directory Knowledge Base

An independent, internal knowledge system for the future Creative Directory AI Website Creative Director. This repository is for structured, traceable design intelligence and retrieval—not a customer-facing website generator or preview renderer.

## Current status

Stage 1 is complete. Backend foundations, catalogue seeding, manual ingestion, provider-neutral retrieval, and Stage 6 local safeguards are implemented. The internal dashboard is now being built against the real backend; automated extraction, AI-assisted ingestion, live PostgreSQL/pgvector validation, and deployment remain incomplete. See [development progress](docs/DEVELOPMENT_PROGRESS.md) for verified checks and limitations.

## Principles

- Preserve provenance and distinguish verified facts, standards, observations, hypotheses, and AI drafts.
- Keep AI-generated content pending human review by default.
- Treat design guidance as contextual, not universal.
- Recommend implementation options with accessibility, performance, licensing, compatibility, and effort in view.
- Keep local development lightweight; no GPU is required.
- Do not incur paid-service costs without explicit approval.

## Repository areas

See [ARCHITECTURE.md](docs/ARCHITECTURE.md) for system boundaries and data flow. Backend API code is under `backend/`, catalogue fixtures under `data/seeds/`, and project planning under `docs/`.

## Local backend

Python 3.14.10 and the project `.venv` are present in the development environment. Activate `.venv`, then from `backend/` run migrations and load the starter catalogues:

```powershell
..\.venv\Scripts\Activate.ps1
python -m alembic upgrade head
python scripts\seed_catalogues.py
python -m uvicorn app.main:app --reload
```

SQLite is the default for local development. To use an authenticated admin API, copy `.env.example` to `.env`, set a unique `APP_SECRET_KEY`, `ADMIN_USERNAME`, and `ADMIN_PASSWORD_HASH`, then generate the password hash with `backend/scripts/create_admin_hash.py`. Never commit `.env` or share the hash/secret.

On Windows, this environment’s App Control blocked SQLAlchemy’s optional compiled extension. If that happens after recreating `.venv`, install SQLAlchemy with the documented source-build option in [the troubleshooting note](docs/SQLALCHEMY_APP_CONTROL_BLOCK.md). Use `python -m alembic` because the standalone `alembic.exe` launcher was also blocked here.

## Backend and dashboard status

The backend has an API, migrations, import/export, local seed loader, contrast calculation, approved-only retrieval, and MVP single-admin authentication. The Next.js dashboard uses a server-side API proxy and HTTP-only token cookie. This is not ready for public deployment; see the Stage A progress and deployment checklist for remaining limits.

The Creative Engine includes provenance-aware profiles, deterministic candidate directions, approved-knowledge references and a stateless complete website blueprint API at `POST /api/v1/creative/blueprint`. A direction must be selected explicitly when comparison cannot recommend one. This remains a deterministic prototype: it does not call an LLM, verify brand claims externally, fetch URLs, persist blueprints, provide customer tenancy, or establish creative quality through human evaluation. See [the API guide](docs/API_DOCUMENTATION.md), [reasoning plan](docs/CREATIVE_REASONING_ENGINE_PLAN.md), [technical walkthrough](docs/CREATIVE_REASONING_ENGINE_TECHNICAL_WALKTHROUGH.md), and [evaluation framework](docs/CREATIVE_REASONING_EVALUATION.md).

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Database schema](docs/DATABASE_SCHEMA.md)
- [Knowledge taxonomy](docs/KNOWLEDGE_TAXONOMY.md)
- [Source catalogue](docs/SOURCE_CATALOGUE.md)
- [Ingestion pipeline](docs/INGESTION_PIPELINE.md)
- [Semantic retrieval](docs/RETRIEVAL.md)
- [Deployment readiness](docs/DEPLOYMENT_CHECKLIST.md)
- [API plan](docs/API_DOCUMENTATION.md)
- [Security](docs/SECURITY.md)
- [Cost estimates](docs/COST_ESTIMATES.md)
- [Development progress](docs/DEVELOPMENT_PROGRESS.md)

## Current scope limits

The starter technology entries and 51 design-topic drafts are pending human review; source-catalogue records are references, not approved findings. SQLite migrations, keyword retrieval, and test-vector search were verified locally. No real embedding provider or embedding data is configured; PostgreSQL/pgvector runtime, dashboard end-to-end browser checks, safe URL extraction, and deployment remain unverified. Stage 6 added local security safeguards and a deployment readiness checklist; public deployment is still blocked on the items in that checklist. No paid services were added.
