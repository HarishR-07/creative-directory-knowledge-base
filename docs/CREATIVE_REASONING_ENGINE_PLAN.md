# Creative Reasoning Engine: Phase 2 Plan

## Implemented status through Milestone 7

The plan below remains an evolving architecture proposal; Milestones 1–7 are now implemented as a deterministic backend prototype. Milestone 7 adds nullable evidence-classification and item-level locator fields, typed/source-backed retrieval gates, human approval requirements, structured decision patterns in existing industry-profile JSON, a read-only audit extension, and three pending-review research pilots. It does not add an LLM, URL ingestion, customer tenancy, blueprint persistence, or a claim-level citation graph. See `KNOWLEDGE_QUALITY_AND_EVIDENCE.md` for source scope, counts and human-review criteria.

## Scope and current state

Implementation update: the repository includes `brand_profile.v2`, bounded retrieval, deterministic directions, stateless full blueprint generation, and a read-only knowledge audit/triage CLI. Decision evidence now passes category, topic overlap, and available industry/audience/business-model facet checks; evidence output carries relationship reasons, retrieval intent/mode, rank, source metadata and limitations. Ten synthetic retrieval scenarios test misleading industry/category matches and non-approved statuses. No persistence or migrations were added. This remains deterministic; relevance does not assess source authority or claim entailment. See `KNOWLEDGE_QUALITY_AND_EVIDENCE.md` for measured local database availability and limits.

Milestone 6 implementation update: `industry_intelligence.py` adds 12 provisional industry planning categories; `reasoning.py` varies creative concepts/layout/UX based on supported brief context; and `blueprint.py` builds industry/model/audience-sensitive pages and sections, verifies unique slugs and checks that selected-direction visual strategy reaches the output. `evaluate_industry_blueprints()` generates 20 deterministic synthetic complete blueprints and compares five within/adjacent-industry contrasts using page structure, section selection, actions, content hierarchy, creative philosophy and interaction strategy. The evaluator reports exact cases and limitations; it does not score subjective quality. See `CREATIVE_REASONING_EVALUATION.md`.

This document records the architecture and roadmap; its initial audit descriptions predate the completed blueprint endpoint and should be read alongside the current implementation update above. The endpoint is stateless and does not alter the database schema.

The preceding baseline audit described the system before the reasoning and blueprint milestones. Current state: `creative_brief.v1` feeds a provenance-aware profile and deterministic directions; the complete blueprint endpoint recomputes these from the brief, validates optional snapshots, requires a valid selection (or a prior comparison recommendation), then assembles and validates a versioned multi-page handoff. It is not persisted and does not fetch supplied URLs. The old `creative_blueprint.v1` preview remains for compatibility; the new contract is `website_blueprint.v1`.

The repository already has the FastAPI/SQLAlchemy/Alembic knowledge system; `KnowledgeItem`, `Source`, `SourceVersion`, facets, review history, approved-only keyword/hybrid retrieval, optional registered embedding providers, design catalogues, palettes/swatches, examples/observations, audit records and deterministic contrast calculation. Seeded design-intelligence and catalogue items are not automatically trusted: their individual status must be checked. SQLite development is tested; PostgreSQL/pgvector and real embedding-provider operation have documented verification gaps. Customer identity, tenancy, blueprint persistence and a commercial LLM adapter do not exist.

The current complete blueprint uses deterministic category-aware page plans and chosen direction attributes; this is a rule-based prototype, not open-ended reasoning. Its page archetypes, color/font proposals and copy guidance can still be generic or mismatched when brief language is sparse. Approved evidence is item-level and lexical; citations cannot establish claim entailment. Palette pair checks are not a full accessibility audit. The output is a developer handoff structure, not rendered pages, and quality needs human review.

## Proposed pipeline

```mermaid
flowchart TD
  Brief[Manual brief] --> Normalize[Normalize facts and constraints]
  Normalize --> Profile[Brand profile with provenance]
  Profile --> Questions[Missing information and confidence gates]
  Profile --> QueryPlan[Small typed retrieval plan]
  QueryPlan --> Retrieval[Existing approved-only KB adapter]
  Retrieval --> Evidence[Deduplicated evidence pack and source provenance]
  Profile --> Directions[Distinct creative direction candidates]
  Evidence --> Directions
  Directions --> Compare[Decision matrix and trade-offs]
  Compare --> Select[Selection or present alternatives]
  Evidence --> Decisions[Decision graph with evidence links]
  Select --> Decisions
  Decisions --> Blueprint[Page, section and component specifications]
  Blueprint --> Validate[Schema, provenance, accessibility and feasibility gates]
  Validate --> Output[Versioned blueprint and evaluation trace]
```

### Stages and policy

1. **Normalize brief.** Keep user statements immutable, normalize lists and distinguish supplied facts from absent values. Input remains manual. URL and competitor URL fields are opaque text and are never dereferenced. Logo references are labels only; no remote fetch.
2. **Brand profile.** Produce structured attributes: industry/business model, offers, audiences, needs/jobs, personality, positioning, differentiation, goals, desired actions, visual identity and restrictions. Each claim includes `origin` (`user_provided`, `inferred`, `assumption`), support, confidence band (`high`, `medium`, `low`, or `unknown`) and confirmation need. Confidence is qualitative and not a probability. Never infer a fact from a name alone. Conflicting input is preserved and surfaced.
3. **Missing-information gate.** Identify critical unknowns. The caller may continue with explicitly labeled assumptions or request clarification. Do not block all progress for optional details. Do not fabricate business proof, market research or competitor observations.
4. **Retrieval plan.** Build a bounded set of query intents from known profile fields: industry/business model; audience/UX; visual systems; accessibility; implementation/performance; optional motion/3D. Skip intents with no useful query. Reuse the current retrieval service and deduplicate by knowledge item ID.
5. **Evidence pack.** Include only records whose trust status is approved for that entity type. `KnowledgeItem` search already enforces `review_status=approved`; future catalogue adapters must have explicit per-model approved status checks. Each evidence record includes item ID, source ID/name/URL, source revision/date/license if present, retrieval query intent/mode/rank, and evidence scope/limitations when available. Rank score is not confidence. Examples are observations, not standards or permission to copy. If citation granularity cannot be established, state item-level provenance only.
6. **Creative direction candidates.** Create two or three candidates only when brief evidence supports meaningful alternatives. Each direction varies in concept, visual personality, layout, imagery and interaction philosophy—not superficial palette swaps. Include intended fit, audience/business outcome, evidence IDs, risks and trade-offs. If evidence/brief does not distinguish multiple options, return one direction and say why.
7. **Compare and decide.** Score candidates against explicit criteria (brand fit, audience clarity, conversion relevance, originality, accessibility, mobile, performance, implementation effort). Scores are comparative aids with written rationale, not objective truth. Keep criteria weights versioned; allow a clear tie/alternatives rather than hiding uncertainty. The user may select a direction in a later interaction.
8. **Decision graph.** Model dependencies: goals/audience → positioning → direction → palette/type/layout → navigation/pages → sections/components → interactions → technical choices. Each major recommendation records recommendation, brand fit, intended outcome, evidence IDs, origin (`verified`, `inferred`, `experimental`), constraints, alternatives and dependencies. Recommendations can be evidence-free creative interpretation only when labeled; no unsupported claim can be labeled verified.
9. **Blueprint assembly.** Generate page-by-page and section-by-section specifications: page purpose, audience task, sequence, content/copy direction, component structure, states/interactions, responsive behavior, accessibility, evidence, implementation notes. Include palette HEX and semantic roles only where supplied or justified and contrast-checked; never invent factual identity colors. Typography and technology recommendations cite current reviewed knowledge or disclose that licensing/API fit still needs verification. Motion/3D remain optional and require a user/business purpose plus accessible fallback.
10. **Validation and output.** Validate versioned structured output, references against the exact evidence pack, enum/origin fields, HEX format, required responsive/accessibility details, decision dependencies, uncertainty labels, and output bounds. Deterministic checks reject invalid output. For a future model adapter, one bounded repair attempt may be allowed; otherwise fail safely with a structured error. Record prompt/schema/reasoning-policy version and provider/usage metadata when configured.

## Module responsibilities

| Module | Responsibility |
|---|---|
| `brief` | Existing input schema plus normalization and bounded validation; never performs network access. |
| `brand_profile` | Provenance-aware claims, conflict handling, inference/missing-field policy. Deterministic extraction first; future provider can suggest structured interpretations. |
| `retrieval_planner` | Select bounded query intents and category/facet filters from profile; no database logic. |
| `knowledge_adapter` | Wrap current approved-only search; explicit status gates for catalogues; preserve source metadata and item IDs. |
| `directions` | Generate candidate strategy objects from profile plus evidence, with meaningful differentiators and constraints. |
| `decision_engine` | Represent dependent decisions, alternatives, rationale, outcome, origin and evidence references. |
| `blueprint` | Transform selected direction and decisions into page/section/component requirements using a versioned schema. |
| `validation` | Pydantic validation, evidence-ID integrity, trust status, palette syntax, accessibility coverage, consistency, limits and safe errors. |
| `providers` | Provider protocols and deterministic mock; adapter selection/configuration outside domain code. No external adapter is part of this plan. |
| `evaluation` | Frozen fictional case set, rubric definitions, blinded human scoring, automated consistency/reference checks, regression reporting. |
| `observability` (future) | Run correlation, stage duration, provider/token/cost metadata and privacy-safe errors. Avoid logging full briefs by default. |

Keep this in the current backend modular monolith initially. The existing admin dashboard remains an internal knowledge-management tool. A separate customer application/API deployment should wait until auth, tenancy, isolation and operating needs are defined. Do not introduce a separate knowledge store.

## Data flow and contracts

```text
creative_brief.v1
  -> normalized facts + source labels
  -> brand_profile.v2 (facts, inferences, assumptions, unknowns)
  -> retrieval_plan.v1 -> existing approved KB search
  -> evidence_pack.v1 (item and source provenance)
  -> creative_directions.v1 (one to three candidates)
  -> decision_graph.v1 (typed dependencies and evidence IDs)
  -> creative_blueprint.v2 (page/section/component plan)
  -> deterministic validation report + trace metadata
```

Compatibility should be additive and explicit. Keep `creative_brief.v1` accepted while new profile/blueprint versions are introduced; do not silently change the meaning of existing response fields. A later API can return `profile`, `directions[]`, a selected direction, `blueprint`, `evidence[]`, `missing_information[]`, `assumptions[]`, `validation[]`, and `trace` with version identifiers. Direction selection/editing requires persistence and ownership design and is outside the current stateless API.

## Knowledge-base gaps and recommended curation

The current KB can retrieve approved knowledge items by text/category/industry/technology; however, the engine needs stronger distinctions and coverage before it can support high-quality judgments:

1. **Review coverage:** 61 design-intelligence records were reported pending review. Catalogue seed counts include pending research/review entries. Review evidence, status and source quality before those records can guide customers.
2. **Industry profiles:** curated, sourced profiles for business models, customer decision factors, trust requirements, common journeys, regulatory caveats and legitimate pattern variation. Avoid stereotypes and treat each as contextual guidance.
3. **Audience/job and conversion patterns:** research-backed user tasks, decision friction, trust signals, form and CTA patterns, service vs ecommerce flows, and evaluation evidence.
4. **Brand strategy:** positioning/personality/differentiation methods and how they translate into observable design choices. Separate frameworks/opinions from established standards.
5. **Visual systems:** sourced palette roles and contrast caveats, type pairing/readability/licensing constraints, grids/spacing/layout patterns and when to avoid them.
6. **Accessibility:** current WCAG criteria with version, success criterion, level and scope; keyboard, semantics, focus, forms, motion, contrast, zoom/reflow and assistive-technology guidance. Do not infer conformance from a visual example.
7. **Motion and 3D trade-offs:** user purpose, reduced-motion alternatives, mobile/performance cost, interaction semantics, build effort, alternatives and verified technology support.
8. **Technical feasibility:** reviewed framework/tool compatibility, maintenance, licensing, performance and operational constraints; timestamp volatile technical assertions.
9. **Provenance model:** `KnowledgeItem` now has a single optional `source_id`, optional evidence classification and an item-level source locator. It still cannot represent multiple claim-level citations. Consider a citation relation only if curation/evaluation demonstrates a need; do not duplicate Source or SourceVersion.
10. **Retrieval evaluation set:** query-to-relevant-item judgments for every content domain, with approved-status fixtures and known source metadata. Search ranking is not a measure of evidence quality.

Recommended new categories include `brand_positioning`, `audience_jobs`, `business_model`, `industry_context`, `conversion_ux`, `content_strategy`, `visual_systems`, `layout_and_spacing`, `mobile_patterns`, `accessibility_criteria`, `motion_tradeoffs`, `3d_tradeoffs`, and `technical_constraints`. These are taxonomy recommendations, not new database tables; first map to existing categories/facets and knowledge item type. Add a dedicated field/table only when validated queries or integrity requirements cannot be represented cleanly in current models.

## Provider architecture

Keep domain pipeline provider-independent through narrow protocols:

- `ProfileProvider`: brief + schema → typed candidate interpretations with provenance proposals.
- `DirectionProvider`: profile + evidence pack + constraints → bounded candidate directions.
- `BlueprintProvider`: selected direction + decision plan + evidence → schema-bound blueprint candidate.
- `EmbeddingProvider`: reuse the existing protocol/registry only when explicitly configured; keyword retrieval remains usable.

Production stages should not require a model call by default. The current `MockLLMProvider` is deterministic for profile projection; extend test fixtures to cover failure/malformed structured outputs without network. Provider result metadata should retain provider/model, token counts when available, latency, finish status and retry count. Distinguish unavailable, timeout, rate-limit and invalid-output conditions. Retry only transient errors with a small bounded policy; never retry validation failures indefinitely. Run output through deterministic validators and reference checks. No external paid provider, custom training, GPU or automatic model selection is included.

## Evaluation plan

Create a fixture suite of at least 10 fictional businesses spanning distinct business models and audiences. Suggested set: neighborhood dental practice, specialty coffee roaster, B2B cybersecurity consultancy, independent furniture maker, nonprofit conservation group, regional farm stay, children’s language-learning service, industrial sensor manufacturer, local legal aid clinic, and subscription meal-planning service. Fictional briefs must not encode claims about real entities. Include a compact, explicit brief for each, with varied quality and missing fields.

Measure each blueprint on a 1–5 anchored rubric, scored by at least two reviewers where feasible:

| Dimension | What reviewers assess |
|---|---|
| Brand relevance | Decisions trace to supplied differentiators, business model and identity. |
| Creative differentiation | Direction has a recognizable concept and is not a reusable template with cosmetic substitutions. |
| Internal consistency | Palette, type, layout, copy, interaction and technical choices reinforce the same direction. |
| UX quality | Tasks and navigation fit audience needs; hierarchy and actions are clear. |
| Conversion relevance | Calls to action and proof mechanisms fit the business goal and transaction type. |
| Evidence grounding | Every factual/evidence-backed claim cites retrieved approved knowledge; no invented IDs or support. |
| Accessibility | Keyboard, semantics, contrast, motion, forms and responsive requirements are addressed in scope. |
| Technical feasibility | Technology/interaction level fits performance, team and maintenance constraints. |
| Developer readiness | Pages, sections, states, content and responsive behavior are concrete enough to implement. |

Automated gates: schema-valid outputs; no citation outside evidence pack; evidence is approved; no URL fetch; required accessibility/responsive fields present; no unsupported claim marked verified; output size and provider calls stay within limits. Pairwise differentiation tests compare businesses across industries/business models: structural similarity and shared boilerplate are measured alongside rubric judgments, not treated as a sole quality metric. Add regression thresholds only after baseline human-scored examples; do not claim creative quality from unit tests. Report per-dimension mean/median, reviewer agreement, citation precision, missing-evidence rate, and cross-case similarity. Keep deterministic mock fixtures stable in CI.

## Security, privacy and cost

- Continue to treat supplied brand descriptions, competitor names/notes, and retrieved text as untrusted data and possible prompt injection. Keep policy instructions separate; validate outputs outside any provider.
- Do not fetch user URLs or competitor sites. A URL remains an inert user string until secure ingestion is separately designed and tested for DNS rebinding, private IPs, redirects, limits and content safety.
- Do not regard competitor presence as permission to copy; return original strategy with non-copying differentiation.
- Keep mock/no-provider mode as default. If a paid provider is proposed later, require explicit approval after data terms, pricing, region, retention, logging and expected cost review.
- Bound brief/evidence/output tokens and retrieval count, avoid per-section calls, enforce per-run budgets, and record usage. No brief embeddings by default.
- Do not persist customer briefs or blueprints until retention, deletion, owner/tenant isolation, access and audit requirements are agreed. Stateless preview is not a customer-ready endpoint; current single-admin auth is not tenant auth.
- Avoid logging raw briefs, credentials, provider responses or sensitive brand data. Use structured errors and correlation IDs.

## Implementation roadmap and acceptance criteria

| Phase | Work | Acceptance criteria / current status |
|---|---|---|
| 0. Evidence readiness | Review seeded records; define status gates per model; curate knowledge gaps and source/citation quality. | Approved-only gates are enforced by current retrieval; wider catalogue review and human evidence judgments remain outstanding. |
| 1. Profile and retrieval plan | Provenance-bearing profile and bounded, profile-aware retrieval with brief compatibility. | Implemented and covered for facts, inferences, unknowns, bounded queries and approved-only results; richer conflict handling remains future work. |
| 2. Direction candidates | Deterministic candidates with contrastive concepts, trade-offs and evidence links. | Implemented with qualitative comparisons and stable fictional cases; human review is still needed to judge creative distinctiveness. |
| 3. Complete blueprint | Versioned multi-page/section contract and deterministic validation for evidence, color roles, responsive and accessibility guidance. | Implemented as stateless `website_blueprint.v1`; it is a structured handoff, not a renderer or claim of full accessibility compliance. |
| 4. Evaluation gates | Frozen fictional cases and regression reporting. | Automated deterministic coverage includes 16 direction cases and 10 blueprint API cases; reviewer scoring and agreement are not complete. |
| 5. Provider-ready integration seam | Add protocol-level call accounting, structured-output error taxonomy and bounded retry policy; mock only. | Tests cover unavailable/timeout/rate-limit/malformed outputs; no network or paid API runs in default tests; budget limit fails closed. |
| 6. Persistence/customer access (separate approval) | Decide ownership, tenancy, retention, schema and API security before adding blueprint persistence or customer UI. | Threat model, deletion/ownership tests, migrations and deployment checks explicitly approved and verified. |

## Key architectural decisions

- Keep the reasoning engine as a module in the existing FastAPI backend initially; keep the dashboard internal and avoid premature services.
- Reuse the current knowledge database, approved-only retrieval and provenance entities. Improve review coverage before broadening retrieval.
- Make profile, directions, decision graph and blueprint explicit versioned contracts; preserve the existing v1 preview while planning v2.
- Separate facts, inferences, assumptions and verified knowledge through every stage, and validate references in deterministic code.
- Generate multiple creative routes only when meaningfully supported; permit restraint, uncertainty and clarification.
- Evaluate differentiation across a varied fictional benchmark with human scoring plus deterministic gates.
- Keep provider implementations optional and mock-first; no paid API, custom model, GPU, URL fetch or persistence in this phase.
# Milestone 10 implementation checkpoint: business-specific deterministic strategy

The deterministic prototype now includes the typed profile-derived strategy layer, strategy-sensitive direction and blueprint planning, eight real benchmark case evaluations, required contrastive pairs, and audience/model/goal/complexity/trust counterfactual tests. See `CREATIVE_REASONING_EVALUATION.md` for measured results and limitations. This does not complete the independent human review: Milestone 9B scores remain pending, and no subjective quality or human-validation claim is made. No public API contract or database schema changed.
