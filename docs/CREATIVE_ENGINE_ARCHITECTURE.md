# Creative Engine: Phase 1 Architecture Proposal

## Milestone 10 implementation update

`backend/app/creative_engine/strategy.py` now derives a typed, deterministic website-strategy object from provenance-aware profile attributes. Each signal records its value, input attribute names, confidence, origin, and rationale; missing model, audience, positioning, goal, or action remains explicitly unknown. Inferences are labeled as such and do not create brand facts or evidence citations.

The strategy carries model type, audience emphasis, visitor journey, requested conversion, proof/content needs, product-complexity hypothesis, trust-information needs, and unknown inputs. Direction reasoning uses those signals alongside positioning, differentiators, audience, and offers. Blueprint planning now changes homepage section emphasis, inner-page purpose/selection, and interaction guidance for distinct specialist workflow, cross-role use-case, and multi-audience learning needs. Existing API schemas remain unchanged; this is an internal deterministic policy layer.

`evaluate_real_brand_strategies()` reads the committed eight-case input file and reports two required contrast pairs across ten strategy and structure dimensions. It is a regression detector, not a quality score. Synthetic counterfactual tests vary audience, model, goal, product complexity, and trust language. Automated contrast success does not establish a fit judgment; Milestone 9B independent human ratings remain pending.

## Implemented status through Milestone 7

This proposal is now partly implemented as a deterministic prototype. Knowledge items have explicit evidence classification and an item-level source locator. Industry profiles can store optional decision patterns linked to knowledge item IDs and applicability tags. A reviewed profile pattern can replace a matching provisional decision only when its audience/business-model tags match and each referenced source-backed, classified knowledge record is approved and passes the existing relevance check. Otherwise the Milestone 6 heuristic remains. The three researched pilot profiles and eight records are currently pending review, so none is active. This is a data-driven extension, not an LLM or a claim that industry research proves facts about an individual brand.

Status: stateless deterministic prototype with complete blueprint assembly and a read-only knowledge-quality layer. The backend provides provenance-aware `brand_profile.v2`, bounded profile-aware retrieval, approved-only evidence, decision-specific category/topic/context relevance gates, evidence relevance metadata, and `POST /api/v1/creative/blueprint`. A local audit CLI reports inventory, provenance gaps, review priorities, topic/industry coverage and retrieval readiness without changing records. The actual configured local database currently lacks application tables, so no live inventory counts are available. Relevance rules do not verify authority or claim entailment; source trust and creative quality still need human review. Persistence, customer authentication/tenant isolation, external LLM, URL fetching and customer UI remain unimplemented. See `KNOWLEDGE_QUALITY_AND_EVIDENCE.md` for methodology and limitations.

Milestone 6 adds a deterministic industry-planning heuristic layer, business-model/audience-aware creative alternatives, specialized page and section plans across 12 initial evaluation categories, selected-direction consistency validation, and 20 synthetic complete-blueprint cases with five structural contrast pairs. The industry archetypes are explicitly hypotheses, not universal findings. Existing seeded industry profiles are placeholders and pending research; only approved knowledge retrieved through the existing relevance gate can be attached as evidence. Automated structural separation does not establish creative quality; human review remains required.

## Executive recommendation

Build the first engine as a separately deployable, customer-facing application with a versioned API boundary, while initially implementing its domain services as a package in this repository's FastAPI backend. Keep the existing Next.js application internal to knowledge management. This modular-monolith approach shares the current database and retrieval implementation without treating the admin dashboard as a customer product. Split the engine into a service only when independent deployment, scaling, or isolation has a demonstrated need. Expose a narrow consumer API and separate authorization policy from admin routes before customer access; current authentication is a single-admin foundation, not tenant-ready.

Start synchronous for a bounded, single blueprint request. Persist a blueprint/run record and status for recovery and audit; introduce a worker queue when measured latency or volume requires it. Do not add a second knowledge store, train a model, fetch arbitrary URLs, or require a paid provider.

## Repository audit at verified revision

Inspected the checkout at `6477a4079ff6d6155181e1e1e5ca5b0483224fea`, including backend models, schemas, routes, retrieval, migrations, tests, seeds, and architecture/security/retrieval/API/progress documentation. The working tree was clean at inspection.

| Concern | Implemented today | Consequence for the Engine |
|---|---|---|
| API/runtime | FastAPI app in `backend/app/main.py`, Pydantic schemas, SQLAlchemy session and Alembic history; SQLite local default, PostgreSQL/pgvector support designed | Add an `engine` domain module and router, not a parallel API/database. Customer auth/tenant isolation needs design first. |
| Knowledge | `KnowledgeItem` includes type, category, summary/details, review status, optional evidence classification and source locator, and optional `source_id`; facets cover industry, business model, audience, task, technology and tag | One source link per item is not sufficient for precise claim-level citations or multiple independent references. |
| Trust/review | Knowledge can be draft, pending review, approved, rejected or archived; editing approved content returns it to pending review. Search and embedding generation only use approved knowledge. | Preserve this trusted default. An empty approved corpus means disclose no supporting KB evidence rather than silently fall back to draft records. |
| Retrieval | Keyword search supports category and industry/technology facets. Hybrid retrieval combines lexical and embedding ranks with reciprocal-rank fusion. Provider-neutral embedding contract exists; provider must be registered. | Reuse `search_knowledge`; treat scores as rank signals, not confidence. No real embedding provider is configured or runtime-verified. |
| Provenance | `Source` tracks URL, type, license, revision, verification date and research metadata; source versions store original URL, extraction method, hash, text and retrieval time. Knowledge items can store a source-section locator. | Citations remain one-source-per-item and are not sentence/claim-level. |
| Catalogues | Technology, industry, design-intelligence, palettes/swatches, examples/observations, facets, ingestion, review and audit models exist. | These are reusable data, not authorization to recommend every seeded item: many catalogue records are pending research/review. Check each catalogue status explicitly. |
| HTTP interfaces | Health/admin and knowledge operations; stateless brand-profile, directions, legacy blueprint preview and complete `/api/v1/creative/blueprint`; approved-only search and contrast | Creative endpoints are prototype interfaces, not tenant-authorized customer APIs. Complete blueprint uses approved evidence packaging but does not claim semantic verification. |
| Tests and operations | Retrieval tests include approved-only behavior and deterministic vectors; docs report 24 backend tests, SQLite migrations/seeding, frontend checks/build passed. Dashboard HTTP/browser integration, PostgreSQL/pgvector, actual embeddings, and production readiness remain unverified. | Add deterministic engine tests and later explicit integration gates; do not describe unverified deployment/provider behavior as ready. |

The handover reports 61 seeded design-intelligence records, all pending review. The current checkout documentation also describes other seeded catalogues and pending statuses. Before using any catalogue, query actual status and provenance; never infer approval from its presence in the database. The currently implemented source relation is optional and singular for a knowledge item, even though broader design docs describe richer citation models.

### Reusable code

- FastAPI app/router pattern, settings, DB session, SQLAlchemy models and Alembic baseline.
- Pydantic request/response validation and bounded request-body middleware.
- `search_knowledge`, approved-only filtering, industry/technology facets, keyword fallback, optional hybrid retrieval and `EmbeddingProvider` protocol.
- `Source`, `SourceVersion`, `KnowledgeItem`, `KnowledgeFacet`, `KnowledgeChunk`, `KnowledgeEmbedding`, `ReviewHistory`, `IngestionJob`, `AuditLog`, and design catalogue entities.
- Deterministic color contrast helper and retrieval ranking evaluation utilities.
- Manual ingestion and documented SSRF/security safeguards as prerequisites; manual text ingestion itself does not fetch URLs.

### Missing capabilities and risks

- No LLM/provider protocol, mock language model, structured generation/repair path, token/cost accounting, or blueprint schema/version.
- No brand/project/blueprint persistence, customer identity, tenant isolation, quotas, or consumer authorization policy.
- Search returns whole items and rank metadata, with evidence classification and an optional item-level locator; it does not establish claim-level entailment or typed source confidence. Some source/catalogue records remain pending status.
- Technology/catalogue approval semantics are not uniform with `KnowledgeItem`; consumer retrieval must implement an explicit allowlist of trusted statuses by entity type.
- No verified production PostgreSQL/pgvector or real embedding quality; dashboard HTTP/browser integration not verified; authentication is single-admin and production deployment is gated.
- No safe URL fetcher. Website URL and competitor inputs are plain user-supplied context only in Phase 1; do not dereference them.
- Prompt injection from supplied text/retrieved content, unsupported brand assertions, data retention, external provider disclosure, licensing, cost spikes, and stale source content require explicit controls.

## Proposed architecture

```mermaid
flowchart LR
  Client[Customer application, later] --> API[Versioned Engine API]
  API --> Validate[Input validation and provenance labels]
  Validate --> Understand[Brand understanding]
  Understand --> Retrieve[Approved knowledge retrieval adapter]
  Retrieve --> Evidence[Evidence pack with source IDs]
  Understand --> Reason[Decision and blueprint orchestration]
  Evidence --> Reason
  Reason --> LLM[Provider interface: mock by default]
  LLM --> ValidateOut[Schema validation and evidence checks]
  ValidateOut --> Store[Blueprint/run persistence and usage record]
  Store --> API
  Retrieve --> KB[(Existing knowledge database)]
  Admin[Internal dashboard] --> KB
```

The LLM does not query the database, choose its own access scope, or invent citation IDs. Deterministic code builds the evidence pack, validates IDs against retrieved results, computes contrast where applicable, enforces required output fields, and records run/provider usage. The model proposes structured decisions; an orchestrator checks completeness, evidence links, missing inputs and constraints before saving a versioned blueprint.

### Data flow

1. Accept manually entered brand facts, preferences, restrictions, objectives, products/services, audience, competitors and desired action. Website URL and logo are metadata/context only; no URL fetch or remote image retrieval.
2. Normalize input and attach origin labels: `user_provided`, `user_supplied_document` (future), `model_interpretation`, or `assumption`. Never re-label an interpretation as a verified fact.
3. Produce a structured brand profile with unknowns and clarification needs. Do not infer factual claims from a brand name alone.
4. Generate a small set of retrieval queries from the profile and business objective. Call existing approved-only search with explicit category/industry/technology filters where known. Keep retrieval count bounded and deduplicate by knowledge item ID.
5. Build an evidence pack containing item IDs, text, status, source identity/URL/revision/verification date when available, retrieval mode and rank. Exclude pending/rejected/archived material. For non-`KnowledgeItem` catalogues, filter to explicitly reviewed/approved status; if this cannot be established, omit it from trusted evidence.
6. Make linked decisions: goals/audience → direction → palette/type/layout → page architecture → section behaviors → conversion/content → motion/technology. Every knowledge-derived decision references zero or more evidence IDs from the pack; original creative judgment is explicitly labeled as interpretation and must not claim evidence it lacks.
7. Validate the structured output, all evidence IDs, hex colors, required sections, assumption labels, accessibility/reduced-motion coverage, responsive behavior, and explicit restraint/avoidance rationale.
8. Persist run status, schema version, prompt/template revision, provider/model identifier, usage/cost fields when returned, retrieved item IDs, timestamps and blueprint JSON. Log metadata, not raw secrets or unnecessary brand content. Return blueprint and unknowns.

## Components and responsibilities

| Component | Responsibility |
|---|---|
| `engine.api` | Versioned create/get endpoints, request limits, auth dependency, stable error mapping. No provider calls in route handlers. |
| `engine.schemas` | Strict versioned input/profile/evidence/decision/blueprint schemas; bounded text, arrays, URLs as strings pending safe ingestion. |
| `engine.brand_profile` | Deterministic normalization and origin labels; provider-assisted extraction is optional and cannot override user facts silently. |
| `engine.retrieval` | Query planning and adapter around current approved search; entity-specific review gates, deduplication and traceable evidence packaging. |
| `engine.reasoning` | Reusable stages and decision graph; explicit constraints and evidence/interpretation separation; avoid overengineering every brand. |
| `engine.providers` | `LLMProvider` and existing-style `EmbeddingProvider` protocols; mock deterministic provider registered by default in development/tests. No default external adapter or key. |
| `engine.validation` | Schema validation, reference integrity, unsupported citation rejection, completeness and deterministic checks. Bounded repair only if a configured provider is enabled. |
| `engine.persistence` | Blueprint/run status and schema/prompt/provider/usage metadata, retrieved IDs and output revision; later migration only after implementation approval. |
| `engine.observability` | Correlation/run IDs, stage timings, failure classes and token/cost accounting; avoid logging prompt contents by default. |

## API proposal

Prefix future endpoints with `/api/v1/creative`. The existing `/api/v1/search` remains an admin interface until a separate consumer auth/policy is designed.

| Method and path | Purpose |
|---|---|
| `POST /api/v1/creative/blueprints` | Validate a manual brand brief, create a run, and return a blueprint for synchronous bounded execution; later may return `202` and a run ID if moved to a worker. Require an idempotency key for retry-safe creation. |
| `GET /api/v1/creative/blueprints/{blueprint_id}` | Return saved versioned blueprint and run state subject to owner/tenant authorization. |
| `GET /api/v1/creative/runs/{run_id}` | Poll a queued run if asynchronous processing is introduced. |
| `GET /api/v1/creative/capabilities` | Report supported schema version, enabled provider mode (`mock`/configured), and whether semantic retrieval is active; never disclose secrets. |

Expected errors: `422` invalid input/output constraints, `401/403` auth/ownership, `404` unknown resource, `409` idempotency conflict, `429` quota, `503` required provider unavailable. Use stable machine-readable codes and correlation IDs; do not leak provider exceptions.

## Input and output schema proposal

Illustrative JSON, to become strict Pydantic models with `extra="forbid"`, bounded lengths and explicit schema versions:

```json
{
  "schema_version": "creative_brief.v1",
  "brand": {
    "name": "Example Studio",
    "website_url": null,
    "business_description": "User supplied description",
    "products_services": ["Service A"],
    "target_audience": ["Audience description"],
    "objectives": ["Generate qualified enquiries"],
    "competitors": [],
    "desired_action": "Book a consultation",
    "preferences": [],
    "restrictions": [],
    "existing_visual_identity": {"logo_reference": null, "colors": [], "notes": null}
  },
  "generation": {"locale": "en", "detail_level": "full", "retrieval_limit": 12}
}
```

Output envelope: `schema_version`, `blueprint_id`, `run_id`, `created_at`, `brand_profile`, `missing_information[]`, `assumptions[]`, `evidence[]`, `blueprint`, and `usage`. Each profile claim has `value`, `origin`, `user_confirmed`, and optional `evidence_ids`; origins are `user_provided`, `extracted`, `interpretation`, `assumption`. An evidence item has `knowledge_item_id`, `title`, `review_status`, `source_id`, source URL/name and revision/date when present, `retrieval_mode`, and `rank_score` (not confidence).

The `blueprint.v1` body must include: executive concept; brand analysis; design direction/rationale; color roles/hex/usage; typography pairings/hierarchy; page list/count; navigation/header; homepage sections in order; inner page concepts; custom business-specific sections; UX/conversion; content/copy direction; imagery/assets; motion/interactions; optional 3D/product storytelling with alternatives; accessibility; responsive behavior; stack recommendation with trade-offs; performance; implementation instructions; and a complete build prompt. Represent every major decision as `{decision, rationale, evidence_ids, origin, constraints_considered, alternatives_or_avoid}`. Require references to match the returned evidence array; empty references are allowed when rationale is original interpretation and labeled accordingly. Use `unknown`/`needs_input` explicitly instead of fabricated values.

## Retrieval and source traceability

Reuse `search_knowledge(db, query, category, industry, technology, provider, limit)` initially. Use keyword-only retrieval when no embedding provider is registered. If embeddings are activated later, use one provider/model consistently for query and corpus; no provider is enabled by this design. Search currently filters `KnowledgeItem` to `approved`, supports category and single industry/technology facets, and combines keyword and semantic ranks when available. Its score is not calibrated confidence.

Build several narrowly scoped searches (industry patterns, UX/accessibility, color/type, architecture/motion/technology) with a low configurable cap and deduplicate. Preserve exact item IDs through every reasoning stage. A provider must return citation IDs chosen from the evidence pack; server validation rejects unknown IDs. Existing items have an optional one-to-one source reference, not claim-level locators. Until a later migration adds multi-source citations/locators, show source metadata as item-level provenance and do not imply a specific sentence in a source supports every claim. Prefer evidence with a verified source/revision/date; describe weaker provenance honestly. Pending-review knowledge remains excluded by default.

## LLM and embedding boundaries

Define `LLMProvider.generate_structured(schema_name, version, system_instructions, input_data, evidence, limits) -> ProviderResult`, with result fields for parsed payload/raw response as appropriate, provider/model, input/output token counts, finish state and latency. Define exceptions for unavailable, timeout, rate limit and invalid output. Provider adapters own API-specific serialization; application services own policy and validation. Keep prompt templates versioned and treat all brief/evidence text as untrusted quoted data, never instructions.

Ship `MockLLMProvider` with deterministic fixtures keyed by input, no network and no token charge; add tests for malformed payloads, missing fields, unknown citations and provider failures. Keep existing `EmbeddingProvider` contract and no-op/keyword retrieval path. Do not add an actual paid provider until owner selects it after data-handling/pricing review. Never train a custom model or require GPU.

## Security, reliability and privacy

- No arbitrary URL fetching or redirects in this phase. Do not resolve `website_url` or competitor URLs server-side. Future ingestion requires DNS/IP checks, redirect revalidation, scheme allowlisting, time/size/content-type limits and dedicated SSRF tests.
- Treat brand text, competitor notes, uploaded material and retrieved knowledge as untrusted data. Isolate them from system policy, delimit content, instruct providers to ignore embedded instructions, and validate outputs outside the model.
- Keep customer API auth separate from the current single-admin bearer auth. Before multi-user access, establish ownership/tenant boundaries and enforce them in every read/write query. Apply quotas and rate limits before exposing generation publicly.
- Bound request, field, list, retrieved evidence and output sizes; impose provider timeouts and bounded retries. Use idempotency for create. Fail closed on invalid output or uncertain approval status.
- Persist minimal necessary brand data; define retention/deletion, backup and access policy before launch. Do not log secrets, full briefs or raw provider responses by default. Record provider/model, prompt/schema versions, latency, usage and cost metadata.
- Do not treat competitor research as permission to copy. Recommendations must be original and explain differentiation.
- Ensure motion can be omitted; include reduced-motion behavior, keyboard and semantic alternatives, mobile behavior and performance costs in applicable decisions. Validate color contrast deterministically and identify the applicable criterion rather than asserting compliance from a ratio alone.
- Keep source licensing and verified dates visible in evidence metadata. A curated example is inspiration, not proof of accessibility/performance or a reusable asset.

## Testing and cost controls

Deterministic unit coverage: input bounds/origin labels; no unsupported brand facts; approved-only evidence; catalogue review gates; retrieval query/dedup behavior; source ID integrity; strict schema/version validation; no invented citation IDs; prompt-injection fixture; unknown/missing inputs; restraint cases; color validation/contrast; provider timeout/error/invalid response; idempotency; ownership checks; and cost/token accounting. Use mock providers only in normal CI. Add DB integration against disposable SQLite for basic persistence and a separate PostgreSQL/pgvector gate before claiming that backend is verified. Add API auth/tenant integration and adversarial security tests before external launch. Evaluate retrieval with curated expected evidence cases using existing precision@k/recall@k/reciprocal-rank utility; deterministic mock tests do not establish creative quality.

Cost controls: no provider configured by default; one bounded generation call after deterministic profile/retrieval; avoid per-section LLM calls; cap evidence count and prompt/output tokens; do not embed user briefs by default; cache only where privacy/ownership permits; store provider-reported token usage and compute cost from an explicitly configured rate card; set per-run/user quotas and hard limits; fail if metered use is disabled or over budget. Present vendor terms/current pricing and data processing for approval before enabling paid APIs or services.

## Implementation milestones in dependency order

1. **Trust/data contract:** decide customer identity/tenant ownership, retention, evidence/citation semantics, approved statuses per catalogue, input/output v1 and acceptance criteria.
2. **Deterministic core:** add schemas, origin-labelled profile model, decision/evidence types, mock LLM and output validator; no migrations or external calls.
3. **Retrieval adapter:** call existing approved search, add explicit reviewed catalogue queries only where status semantics are reliable, preserve source IDs, evaluate against curated cases.
4. **Orchestration/persistence:** add blueprint/run models and migration only after schema review; bounded synchronous pipeline, idempotency, usage/audit metadata and failure handling.
5. **Private API:** versioned routes, authentication/ownership policy, quotas, structured errors; keep internal dashboard separate and no customer UI yet.
6. **Provider gate:** compare providers, pricing, privacy and latency; enable an adapter only with explicit approval; retain mock as default and test actual structured output against the same contract.
7. **Verification:** unit and disposable DB tests, auth/ownership/adversarial tests, retrieval evaluation, PostgreSQL/pgvector integration, then deployment readiness review.
8. **Customer experience:** only after API/security gate, design a separate customer-facing app consuming the engine API.

## How the engine creates a distinctive strategy

It turns the brief into labeled brand facts and explicit unknowns, retrieves only reviewed design knowledge that matches the business context, then uses that bounded evidence to connect the audience and business objective to a coherent visual direction, page structure, conversion path, interaction level and implementation choices. Each decision carries its rationale, provenance and constraints. Deterministic validation catches unsupported claims and broken citations; the engine can choose a restrained, fast, accessible design when spectacle does not serve the brand. The result is a traceable, implementation-ready website blueprint rather than a generic prompt.
