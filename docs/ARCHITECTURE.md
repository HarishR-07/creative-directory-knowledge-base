# Architecture

## Purpose and scope

### Implemented status through Milestone 7

The repository also contains a deterministic Creative Engine prototype: brand profiling, approved-only evidence retrieval, creative directions, complete stateless website blueprints, a read-only knowledge-quality audit, and provisional industry planning. Milestone 7 adds nullable `knowledge_items.evidence_classification` and `source_locator` fields, curated source metadata in the existing `Source.research_metadata`, and reusable `IndustryProfile.profile_data.decision_patterns`. No parallel knowledge store was introduced. Three pilot profiles and eight researched knowledge records are seeded as pending review. The engine may use a stored pattern only when the profile and every cited, classified, source-backed knowledge item are approved; Milestone 6 heuristics remain the fallback. See `CREATIVE_ENGINE_ARCHITECTURE.md` and `KNOWLEDGE_QUALITY_AND_EVIDENCE.md` for details and limitations.

This repository will provide the internal, evidence-aware knowledge base that a future Creative Directory application can query. It will not generate complete customer websites, render previews, or produce website code.

### M20 extension

M20 adds typed motion, functional interaction, spatial-storytelling and experience-composition payloads to `DesignIntelligenceRecord.record_data`. They reuse source provenance, human review, audit attestation and approved-only retrieval; no new table or migration is required. Deterministic domain services return explainable M20 decisions, and a coordinator consumes the existing M18 typography and M19 visual-direction services while reporting conflicts and partial results. The UI previews are illustrative contract views, not production rendering or performance measurements. See `milestones/M20_FINAL_VERIFICATION.md` for implementation and verification status.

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
2. PostgreSQL models/migrations, knowledge/source CRUD, imports/exports, and internal dashboard (dashboard is committed; seven SQLite migrations, backend tests, frontend typecheck/build, and local seed verification passed; dashboard HTTP integration and live PostgreSQL remain unverified).
3. Structured design and technology catalogues with sourced starter records.
4. Safe ingestion, AI-assisted drafts, duplicate/conflict checks, review and audit (manual-text ingestion slice is implemented; URL fetching and AI drafts remain pending).
5. pgvector embeddings, filtered retrieval, and evaluation (provider-neutral foundation and local test path are implemented; provider/PostgreSQL validation remains pending).
6. Security review, tests, documentation completion, and deployment preparation.

The current milestone sequence additionally includes a deterministic Creative Engine through Milestone 7; see the status note above and `DEVELOPMENT_PROGRESS.md`. Safe URL extraction, AI-assisted ingestion/provider use, production PostgreSQL/pgvector, customer auth/tenancy and public deployment remain incomplete or unverified. See `REMAINING_WORK.md` for operational gates.
