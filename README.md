# Creative Directory Knowledge Base

An independent, internal knowledge system for the future Creative Directory AI Website Creative Director. This repository is for structured, traceable design intelligence and retrieval—not a customer-facing website generator or preview renderer.

## Current status

Stage 1 (foundation and architecture) is in progress. This stage establishes the project structure and documents the proposed architecture. No application code, database, external service, or paid API is configured yet.

## Principles

- Preserve provenance and distinguish verified facts, standards, observations, hypotheses, and AI drafts.
- Keep AI-generated content pending human review by default.
- Treat design guidance as contextual, not universal.
- Recommend implementation options with accessibility, performance, licensing, compatibility, and effort in view.
- Keep local development lightweight; no GPU is required.
- Do not incur paid-service costs without explicit approval.

## Planned repository areas

See [ARCHITECTURE.md](docs/ARCHITECTURE.md) for the proposed layout, system boundaries, and data flow. The API, dashboard, migrations, and ingestion code are planned for later stages and are not implemented in Stage 1.

## Development prerequisites

The preferred backend uses Python, FastAPI, Pydantic, and SQLAlchemy. The environment checked for this Stage 1 proposal has Node.js 24.18.1, npm 11.16.0, and Git 2.55.0; Python and the `py` launcher were not found. Install a supported Python version before backend implementation. Supabase and AI providers are optional future integrations, not setup requirements for this stage.

## Backend status

Stage 2 backend scaffolding is underway in `backend/`. Admin API routes require a signed bearer token. Before running it, install `backend/requirements.txt`, create a local `.env` from `.env.example`, generate an Argon2 password hash with `backend/scripts/create_admin_hash.py`, and set a unique signing secret. Never commit `.env`. This is MVP single-admin authentication and is not ready for public deployment.

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Database schema](docs/DATABASE_SCHEMA.md)
- [Knowledge taxonomy](docs/KNOWLEDGE_TAXONOMY.md)
- [Source catalogue](docs/SOURCE_CATALOGUE.md)
- [Ingestion pipeline](docs/INGESTION_PIPELINE.md)
- [API plan](docs/API_DOCUMENTATION.md)
- [Security](docs/SECURITY.md)
- [Cost estimates](docs/COST_ESTIMATES.md)
- [Development progress](docs/DEVELOPMENT_PROGRESS.md)

## Stage gate

This commit of work covers documentation and structure only. Database, dashboard, seed records, automated extraction, AI integration, embeddings, and deployment remain future stages.
