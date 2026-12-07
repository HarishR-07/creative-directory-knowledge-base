# Architecture

## Purpose and scope

This repository will provide the internal, evidence-aware knowledge base that a future Creative Directory application can query. It will not generate complete customer websites, render previews, or produce website code.

## Proposed system shape

Start with a modular monolith maintained in one repository:

- **Frontend:** Next.js App Router and TypeScript for the internal knowledge-management dashboard. A server-side proxy keeps backend bearer tokens out of browser JavaScript.
- **API:** Python, FastAPI, and Pydantic. Organize business capabilities as modules rather than separate services.
- **Persistence:** PostgreSQL, accessed through SQLAlchemy and migrations. Supabase is an optional managed PostgreSQL host. Enable pgvector when semantic retrieval is implemented.
- **Background work:** begin with explicit ingestion job records and a simple worker/process boundary; add a queue only when volume justifies it.
- **AI:** provider interfaces for optional classification, structured drafting, and embeddings. No provider or paid API is required for the MVP foundation.

## Proposed repository structure

```text
creative-directory-knowledge-base/
├── backend/
│   ├── app/
│   │   ├── api/              # HTTP routes and dependencies
│   │   ├── core/             # settings, auth, logging
│   │   ├── db/               # session and persistence setup
│   │   ├── models/           # persistence models
│   │   ├── schemas/          # request/response validation
│   │   ├── services/         # domain operations
│   │   ├── ingestion/        # import and permitted extraction
│   │   ├── intelligence/     # structured design domains
│   │   ├── retrieval/        # keyword/vector retrieval
│   │   └── evaluation/       # retrieval evaluation
│   └── tests/
├── frontend/
│   ├── app/                 # Dashboard and same-origin auth/API proxy routes
│   └── README.md
├── database/
│   ├── migrations/
│   └── seeds/
├── data/
│   ├── import_templates/
│   └── examples/
├── docs/
├── scripts/
├── .env.example
└── README.md
```

## Data flow

Sources and manual entries flow through validation and normalization into draft knowledge. Drafts retain provenance and review status. Human review approves, edits, rejects, or archives each item. Only approved, relevant content is eligible for embedding. Retrieval combines filters and keyword/vector ranking and returns provenance with results.

## Major boundaries

- The 20 implementation technologies are catalogue data, not dependencies to install.
- Inspiration galleries provide examples, not authoritative standards.
- Technical and accessibility claims should refer to primary documentation or established standards.
- External content is untrusted input and never application instructions.
- Knowledge records should distinguish standards, verified facts, observations, hypotheses, and AI-generated suggestions.

## Stage plan

1. Foundation and architecture (this stage).
2. PostgreSQL models/migrations, knowledge/source CRUD, imports/exports, and internal dashboard (dashboard source/API implementation is committed at `610979541941711c4fd8eec4d4128552118d1142`; migration 0007 and dashboard runtime validation remain pending; live PostgreSQL remains unverified).
3. Structured design and technology catalogues with sourced starter records.
4. Safe ingestion, AI-assisted drafts, duplicate/conflict checks, review and audit (manual-text ingestion slice is implemented; URL fetching and AI drafts remain pending).
5. pgvector embeddings, filtered retrieval, and evaluation (provider-neutral foundation and local test path are implemented; provider/PostgreSQL validation remains pending).
6. Security review, tests, documentation completion, and deployment preparation.

Stages 4 and 5 remain incomplete; Stage 6 security/deployment preparation is underway. Stage A dashboard code is implemented and pushed, but actual frontend installation/build, browser/API integration, and the current full backend suite are unverified. The repository has seven migrations, through `0007_source_research_metadata`; do not infer migration runtime success from its presence. See `DEVELOPMENT_PROGRESS.md` and `REMAINING_WORK.md` for the current verification status.
