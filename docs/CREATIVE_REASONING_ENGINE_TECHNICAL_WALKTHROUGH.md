# Creative Reasoning Engine: Technical Walkthrough and Proposal Review

## Implementation status update: Milestone 7

The current repository adds a curation layer to the architecture below. Knowledge items now carry one of seven evidence classifications and an optional source heading/page locator; source publisher, authorship, dates and verification state are recorded in the existing `Source.research_metadata` when verified. The relationship remains one source per knowledge item: citations are item-level, not sentence-level. Industry-profile JSON can store decision patterns linked to knowledge-item IDs and applicability tags. The engine loads only an approved profile and verifies that each cited item is approved, classified, source-backed and relevant before a pattern changes a decision. A pattern cannot establish a fact about the submitted business. The three pilot profiles and eight records remain pending human review; no researched pilot content is active by default. See the quality guide for the inventory and review rubric.

## Executive view

The implemented prototype turns a manually supplied brief into a provenance-aware profile, retrieves approved general design knowledge, proposes deterministic candidate directions, then builds and validates a multi-page website blueprint from the selected direction. `POST /api/v1/creative/blueprint` returns a stateless `website_blueprint.v1` response with decision and evidence references, page/section plans, visual systems, UX guidance, implementation notes and explicit gaps. The intention is a traceable creative director workflow, not a generic prompt writer.

The completed blueprint endpoint remains deterministic and rule-based; it is not an LLM and it does not verify brand facts against external sources. It builds on the existing direction generation and comparison engine. Evidence IDs are constrained to the returned approved evidence pack. Lexical evidence selection does not establish source authority or claim entailment. Milestone 6 adds provisional, explainable planning heuristics for 12 industry categories, business models and audiences, plus a 20-brief structural contrastive evaluation. These categories are not complete researched industry knowledge, and automated tests establish stable behavior, not human-rated creative quality.

## 1. Complete architecture and data flow

```mermaid
flowchart LR
  U[Manual brand brief] --> N[Normalize and validate]
  N --> P[Brand profile with claim provenance]
  P --> G[Missing information and assumption gate]
  P --> Q[Retrieval query planner]
  Q --> R[Existing approved-only KB search]
  R --> E[Evidence pack with item and source provenance]
  P --> D[Creative direction candidates]
  E --> D
  D --> C[Compare fit, outcome, cost and constraints]
  C --> S[Selected direction or alternatives]
  S --> J[Decision graph]
  E --> J
  J --> B[Page, section and component blueprint]
  B --> V[Schema, evidence and quality validation]
  V --> O[Blueprint plus evidence and trace]
```

1. **Submit and validate.** The user provides business description, products/services, audience, goals, action, preferences, restrictions and any supplied visual identity. Validate bounded fields and schema version. Treat URLs as inert text; no fetching. Preserve what the user said separately from normalized forms.
2. **Understand the brand.** A profile stage organizes user statements into fields such as business model, audience needs, positioning, personality, differentiators and goals. Each claim records whether it is user supplied, inferred or an assumption, its support, uncertainty and whether clarification is needed. A missing-information gate distinguishes essential unknowns from details the system can safely leave open.
3. **Plan knowledge searches.** The profile creates a small number of query intents, for example industry/business-model patterns, audience tasks, conversion, visual systems, accessibility and technical feasibility. Query count and per-query result count are bounded. Queries with no grounded inputs are skipped.
4. **Retrieve evidence.** The adapter reuses the existing knowledge base search and filters to approved, classified, non-hypothesis records with a source URL. It deduplicates hits and builds an evidence pack containing knowledge item IDs, evidence class, optional source locator and available `Source` metadata. The retrieval score indicates rank only. An item-level source association and locator do not prove every sentence in the item has a citation.
5. **Generate candidate directions.** The direction stage uses brand profile, goals and evidence pack to propose materially different concepts when the inputs support that distinction. A candidate carries concept, personality, visual and layout philosophy, image approach, interaction level, outcome, rationale, evidence IDs, trade-offs and risks. If evidence only supports one coherent route, it returns one route and explains why.
6. **Compare and decide.** A deterministic comparison rubric exposes trade-offs across relevance, audience clarity, conversion, originality, accessibility, mobile, performance and implementation effort. Weights and scores are comparative aids, not objective truth. The output can preserve alternatives or uncertainty instead of forcing a false winner.
7. **Build a decision graph.** Decisions connect goals and audience to strategy, colors/type/layout, pages, sections, interactions and stack. Dependencies make downstream choices explainable: e.g., a conversion goal and a long-consideration purchase can justify proof and comparison sections; these can determine page order and CTA placement. Each decision stores recommendation, rationale, intended user/business outcome, origin, constraints, alternatives and evidence IDs.
8. **Assemble the blueprint.** The blueprint transforms selected decisions into page-by-page and section-by-section requirements, including purpose, sequence, content direction, components, states, interaction behavior, responsive rules, accessibility and developer notes. Colors and type are specific only when supplied or justified; palette choices need semantic roles and contrast checking. Motion/3D remain optional and include accessible alternatives.
9. **Validate and return.** Pydantic and deterministic validators check schema version, bounds, evidence references against the exact pack, trusted status, required accessibility/responsive fields, origin labels, color syntax and consistency. A future model response that fails validation receives at most a bounded repair attempt, then a safe structured failure. Return the blueprint, evidence, assumptions, missing information and trace/version metadata.

Source references travel from approved knowledge item → evidence pack entry → decision's `evidence_ids` → blueprint output. Application validation rejects IDs outside the pack. Claims without evidence remain system interpretations; they are not marked as verified. A profile pattern that actually changes a decision must itself link approved source-backed items that pass decision relevance. Evidence supports general design guidance and never becomes a brand fact.

## 2. How the intelligence becomes brand specific

The useful intelligence is not a prose-generation call by itself. It comes from constraints and relationships between the profile, evidence, options and decisions:

- **Inputs constrain the option space.** A premium brand's stated positioning, purchase context, audience expectations and restrictions differ from an educational platform's learning tasks, safeguarding needs, learner/parent audiences and progression goals. Unknown details stay unknown until confirmed.
- **Evidence changes what can be justified.** The query plan retrieves patterns related to the business model and audience, not merely a generic “website design” query. Only approved knowledge is used as trusted support. If the KB lacks a relevant claim, the engine flags that gap and relies only on clearly labeled interpretation.
- **Candidates make alternatives explicit.** Each route is a coherent set of choices. A luxury route might emphasize considered pacing and material detail, while an alternative could emphasize horological engineering and provenance. A children's learning route might center playful progression and parent confidence, while another might center calm focus and curriculum credibility. These are not recommendations about real brands; they illustrate how differing goals and audiences should lead to different decision premises.
- **Dependencies prevent disconnected styling.** Strategy and audience influence information hierarchy; the hierarchy shapes page and section order; page tasks inform navigation and CTA; interaction decisions must support learning, inspection, or purchase rather than exist as decoration; technical choices must satisfy performance/accessibility and team constraints.
- **Evaluation penalizes template reuse.** Fictional businesses across industries are compared for direction uniqueness, internal consistency and audience/conversion fit. Repeated generic sections and boilerplate reduce the differentiation score. Pairwise similarity is a diagnostic alongside human review, not the sole decision rule.

### Worked comparison: reasoning path, not finished designs

| Reasoning input | Premium luxury watch brand | Children's educational learning platform |
|---|---|---|
| Questions to resolve | Is the primary buyer a collector, gift buyer, or both? What proof of materials, craft, warranty and provenance is confirmed? Is the objective purchase, appointment, or dealer enquiry? | Is the primary user a child, parent, or educator? What age range, learning outcome, curriculum evidence, privacy constraints and enrollment action are confirmed? |
| Retrieval intents | Reviewed guidance on high-consideration commerce, product comparison, provenance/trust, product imagery, accessible product detail and performance. | Reviewed guidance on child-centered learning tasks, parent trust, onboarding, progress feedback, accessible interaction, privacy-aware UX and mobile use. |
| Strategy hypotheses | If craft/provenance is verified, a direction may emphasize detail, material and deliberate pacing. If technical engineering is the differentiator, another route may make construction and precision legible. Avoid unsupported “heritage” or scarcity claims. | If the experience is self-guided learning, a direction may emphasize visible progress and small achievable steps. If parent/educator confidence is central, a route may foreground outcomes, curriculum and oversight. Avoid collecting child data or implying learning efficacy without evidence. |
| Design consequences | Color and type should express the confirmed position and remain legible; product details and proof may precede conversion; zoomable imagery is considered only if it helps product evaluation and works accessibly. | Visual contrast, age-appropriate clarity and calm focus must coexist; learner and adult paths may need distinct information architecture; interaction should teach or orient, with keyboard/touch alternatives and reduced-motion behavior. |
| Comparison criteria | Does the route increase confidence and product understanding without creating inaccessible spectacle or slowing core purchase tasks? | Does the route support learner comprehension and adult trust without distracting from learning or exposing children to unsafe/unnecessary data practices? |

The engine cannot responsibly choose precise colors, typefaces or conversion claims from industry labels alone. It needs supplied identity/preferences and reviewed evidence. Brand-specific output must be grounded in actual brief facts; the examples above are candidate hypotheses pending the fictional brief's facts, not automatic industry stereotypes.

## 3. Knowledge-base integration

### Existing reusable knowledge

The backend has `KnowledgeItem` with category, type, summary/details, review state, optional evidence classification/source locator and an optional source ID; `KnowledgeFacet` supports industry, business model, audience, task, technology and tag; `Source` and `SourceVersion`; review and audit history; approved-only search; optional provider-neutral hybrid/vector search; technology/industry/design records; palettes/swatches; and curated design examples/observations. There is a deterministic color contrast helper.

The current engine evidence adapter calls `search_knowledge`, deduplicates hits, and requires approved status, a non-hypothesis evidence class and a source URL. Its evidence pack carries classification, item-level locator and source metadata. Existing retrieval only covers `KnowledgeItem`; other catalogue entities need their own adapters and verified status semantics. A seeded catalogue row is not trusted merely because it exists.

### Attaching evidence and handling gaps

At each retrieval result, store stable KB item IDs, classification, the optional source locator and available source details. A data-driven profile pattern may change a decision only when the profile and cited items are approved and the cited items pass the same relevance gate. Validation checks membership in the run's evidence pack and approved status. A future contract should connect each reference to the exact claim or rationale it supports; the current source locator is item-level only.

Knowledge gaps can be identified when a query intent returns no approved relevant items, when all hits lack source/provenance quality, or when a required decision has no suitable support. The output should include gap records such as `{topic, query_intent, approved_results, consequence, recommended_curation}`. The engine must not fill gaps using pending records silently. Human review queues can prioritize the missing categories.

Conflicting recommendations should remain visible as competing evidence with scope and context. First check whether they actually conflict or apply to different audiences, devices, goals, or constraints. Preserve both IDs, summarize the contextual difference and either select based on explicit user constraints or report unresolved trade-off. Do not average contradictory advice into a false universal rule.

Evidence kind should be explicit in reviewed content: standard/requirement, empirical finding, contextual guideline, curated observation, hypothesis, or AI draft. Verified facts about the customer's brand are user-confirmed or explicitly sourced; a design observation describes a particular example; a hypothesis is an unverified explanation; an AI-generated suggestion remains an interpretation until supported/reviewed. Current records do not uniformly encode these distinctions or claim-level citations, so this is a curation/schema gap.

### Current knowledge limitations

- Many seeded records remain pending research/review; actual status must be queried at runtime.
- Industry, audience jobs, brand strategy, conversion evidence and accessibility coverage need deliberate curation and review.
- A knowledge item has only one optional source relation; multiple sources and sentence-level citations are not represented. The locator identifies a section/page for the item, not a specific sentence or claim.
- Retrieval scores are ranking signals; there is no calibrated confidence or robust evidence-strength score.
- Preview retrieval is keyword-driven and broad; no real embedding provider is configured, and PostgreSQL/pgvector has not been fully runtime validated.
- Catalogue review/status fields differ by model, requiring per-entity allowlists.
- Examples can inspire but cannot establish their accessibility, performance, licensing, or universal suitability.

## 4. Deterministic logic and future AI responsibilities

| Use ordinary Python / existing infrastructure | Potential LLM use, optional and replaceable |
|---|---|
| Input validation, normalization, limits, provenance labels for user fields, required fields and missing-value detection. | Extract candidate industry, positioning, personality, audience needs and differentiators from long free-form descriptions, each tagged as inference and requiring validation. |
| Retrieval intent construction from known fields; approved-status filtering, deduplication, facets, source packaging and rank metadata. | Propose query paraphrases or classify a brief into the existing taxonomy where deterministic mapping is insufficient. |
| Evidence ID and status integrity; enum, HEX syntax, contrast calculations, required-field checks, output size, URL no-fetch guarantee. | Generate meaningfully different candidate directions and natural-language rationales using bounded profile and evidence context. |
| Comparative rubric arithmetic and constraint checks; stage sequencing; retries/timeouts/error mapping. | Draft page and section copy direction or assemble detailed structured blueprint language. |
| Usage counters and configured cost calculation from provider-reported tokens/rate-card; hard limits. | Interpret nuanced trade-offs; suggestions remain untrusted until schema/provenance/consistency validation. |

Use distinct provider protocols by capability only if tests or actual provider requirements demonstrate value; initially one structured-generation interface may be sufficient. Keep the existing embedding protocol for embeddings. The mock should be deterministic and should exercise output schemas/errors without network. Provider adapters perform serialization only; engine services retain policy. Structured model output is parsed into strict Pydantic models, validated against retrieved evidence IDs/status, then checked by deterministic cross-field validators. Unknown IDs, invalid enums, missing requirements and fabricated provenance fail closed.

Cost controls: no configured provider by default; deterministic pre-processing and retrieval first; one bounded structured call per meaningful stage or fewer; do not call once per section; cap brief/evidence/output tokens; avoid embedding customer briefs; set per-run limits; record provider/model/token usage when provided; compute projected costs only from an explicitly reviewed rate card; disable metered use when no owner-approved cap/configuration exists. Caching requires privacy/tenant-safe keys and retention rules.

## 5. Roadmap with exact implementation slices

The following is a proposed sequence. Paths identify likely modules; do not create every module up front. Combine modules until there is real separation pressure.

| Phase | Modules and files | Reuse and dependencies | Tests | Acceptance / deliverables / status |
|---|---|---|---|---|
| 0. Knowledge readiness | Primarily docs/data review; later perhaps `docs/KNOWLEDGE_TAXONOMY.md`, evaluation fixture JSON under `backend/tests/fixtures/creative_cases/` | Reuse existing review workflow, source metadata, `KnowledgeItem`, `KnowledgeFacet`, `Source`, existing seed catalogues. Depends on reviewer curation, not new tables. | Status allowlist tests per catalogue, provenance completeness checks, retrieval case set with pending records excluded. | Inventory approved evidence by domain; publish gaps and review priorities; no claims that pending seeds are usable. |
| 1. Provenance-aware brand profile | `backend/app/creative_engine/schemas.py`, `service.py`. | Reuses brief contracts; no DB changes. | Known/unknown inputs and deterministic profile cases. | Implemented as `brand_profile.v2`; richer conflict handling remains limited. |
| 2. Retrieval planner/evidence gaps | Add `retrieval_plan.py`; evolve `evidence.py`; maybe typed evidence schemas in existing `schemas.py`. | Reuse `search_knowledge`, approved-only filters, `Source`, `KnowledgeFacet`, current adapter; only build catalogue adapters after status semantics review. Depends on Phase 1 profile. | Query cap/dedup, category facets, no empty/unrelated queries, pending exclusion, source metadata, no-result/gap output. | Stable bounded plan and evidence/gap pack with IDs, intent and honest item-level provenance. |
| 3. Creative directions | `reasoning.py`, `schemas.py`. | Reuses profile/evidence contracts; deterministic, no language-model provider. | Fictional industries, stable candidates, topical evidence validation. | Implemented as deterministic context-sensitive candidate directions and qualitative comparison; creativity needs human scoring. |
| 4. Complete website blueprint | `schemas.py`, new `blueprint.py`, route in `main.py`. | Reuses profile, directions, approved evidence pack and `contrast_ratio`; no migration. | API validation, selection, evidence membership, responsive/accessibility structure, contrast data, statelessness and ten fictional brands. | Implemented as `website_blueprint.v1`; not a graph engine, renderer or verified accessibility certification. |
| 5. Evaluation harness | Add `backend/app/creative_engine/evaluation.py`; fixtures and rubric docs under `backend/tests/fixtures/creative_cases/` / `docs/`. | Reuse `unittest`, existing retrieval metrics, mock provider. Human scoring stays a documented manual workflow initially. Depends on schema stability. | Ten+ fictional industries, pairwise outputs, citation validity, accessibility requirements and determinism. | Baseline report across nine dimensions, metric definitions, reviewer agreement and known limitations; regression cases included in CI. |
| 6. Provider resilience seam | Extend `providers.py`, `service.py`, settings only after API needs known. No external adapter. | Reuse `ProviderResult`, `ProviderUnavailable`, `MockLLMProvider`; no dependency required. Depends on output schemas and cost limits. | unavailable, timeout, rate-limit, malformed schema, bounded retry, usage omission and sanitized error tests. | Capability-based error contract and accounting; mock remains default; external provider remains a separate approval. |
| 7. Persistence/customer security (new approval) | Only after decision: new models/migrations, auth/tenant service and routes. | Reuse current DB only after ownership model. Current single-admin identity is insufficient. | ownership isolation, delete/retention, audit, quotas, migration rollback, auth adversarial tests. | Explicitly approved storage/security design, tested migration and consumer access model. |

### Smallest meaningful first implementation milestone

The original smallest milestone was Phase 1, which is now implemented. The next meaningful validation milestone is human review of the ten fictional blueprint cases using the documented rubric, followed by refinement of page archetypes and evidence relevance before any provider integration.

## 6. Critical review and corrections recommended

### Weaknesses and overengineering risks

1. **Too many speculative modules/protocols.** Separate `ProfileProvider`, `DirectionProvider`, `BlueprintProvider`, many stages and a formal dependency graph may create orchestration overhead before one quality loop exists. Start with a few pure functions and one mock-capable structured provider contract; split only when boundaries prove valuable.
2. **“Decision graph” may be heavier than needed.** A typed list with `depends_on` IDs may deliver traceability without a graph engine or graph database. No graph persistence is justified in the stateless phase.
3. **Scoring gives false precision.** Candidate numeric weights can make subjective design preferences look measured. Begin with written trade-offs and a simple rubric; only add weighted rankings after human evaluation demonstrates consistent value.
4. **LLM direction distinctiveness is not guaranteed.** Prompting for “three different directions” can still yield the same generic concepts. Require candidate contrast dimensions, reject overlap using deterministic checks, and measure with human pairwise evaluation. Do not claim reliable originality from model output alone.
5. **One approved source does not prove recommendation quality.** Approval status is necessary but insufficient: source authority, recency, context, claim scope and evidence type matter. Add curation metadata and narrow claim-level citations before presenting strong evidence language.
6. **Knowledge retrieval may remain sparse/noisy.** Keyword search misses paraphrases and exact facets are incomplete; vectors are unverified in production. Better query planning and curated evaluation may outperform adding embeddings prematurely. Evaluate before choosing a semantic provider.
7. **Profile inference risks stereotyping.** Mapping “industry” directly to expected colors/layouts can yield clichés and harmful assumptions. Ask user-confirmable questions; constrain suggestions by actual audience, positioning and evidence; test counterexamples within the same industry.
8. **Output schema is expansive.** Requiring 20+ blueprint areas from a short brief produces filler. Make sections conditional and distinguish minimum viable blueprint from optional detail; let missing information suppress unsupported specificity.
9. **Color/typography risk of made-up specificity.** Hex output can appear authoritative without brand evidence. Require user-provided colors or label an explicitly proposed palette as a creative proposal, include semantic roles and deterministic contrast results, and avoid claiming brand identity.
10. **Evaluation is expensive and subjective.** Two reviewers across ten cases and nine criteria is useful but not cheap to repeat. Start with five carefully chosen contrastive cases and a smaller rubric for iteration, then expand to ten for release gates. Track reviewer consistency.
11. **Provider accounting is not a cost guarantee.** Token counts may be absent/inaccurate and pricing changes. Use hard request/token caps and owner-set budgets; rate cards are estimates, not billing truth.
12. **Stateless endpoint scope is unclear.** It currently returns a blueprint preview and is not customer-auth protected/tenant-aware. Do not expose publicly. Define admin/local-only access during prototypes and require a threat model before customer access.

### Concrete changes to the original plan

- Replace the implied “three candidate” expectation with conditional one-to-three candidates and minimum contrast checks.
- Add claim/evidence scope and evidence-quality metadata before treating citations as support; item IDs alone are not claim-level citations.
- Make blueprint sections conditional on brief sufficiency, with a compact valid output for sparse input.
- Defer weighted scoring and graph machinery until the first evaluator demonstrates a practical benefit; represent dependencies as simple IDs initially.
- Start with a smaller contrastive evaluation set, then grow to the required 10+ release suite.
- Keep provider abstraction to one structured-generation protocol plus the existing embedding protocol until distinct provider behavior requires more.
- Explicitly classify current fixed-template output as a scaffold, not a brand-specific strategy, and block public/customer deployment until authentication and tenant isolation exist.

## Current implementation vs remaining work

**Implemented:** manual `creative_brief.v1`; provenance-aware `brand_profile.v2`; bounded retrieval; approved-only, decision-specific evidence selection; stateless brand-profile/directions/preview/complete-blueprint endpoints; a read-only knowledge inventory/quality CLI; deterministic directions and a validated multi-page blueprint; ten blueprint API cases and ten synthetic retrieval contexts. Tests establish deterministic behavior and integrity, not factual truth or creative quality. No endpoint calls an LLM.

**Not implemented:** live knowledge inventory in this checkout (application tables are absent from the configured local DB), verified brand-specific source ingestion, rich profile inference beyond narrow rules, catalogue-specific approved adapters, semantic conflict/authority assessment, persisted user selection, rendered customer UI, completed multi-reviewer quality evaluation, provider retries/timeouts/cost budgets, customer auth/tenancy, URL ingestion, paid LLM adapters, and production PostgreSQL/pgvector validation.

**Recommendation:** human-review the fictional blueprint cases and refine content-specific archetypes and evidence relevance before enabling any external provider or customer-facing access. See `CREATIVE_REASONING_EVALUATION.md`.
# Milestone 10: deterministic strategy and blueprint sensitivity

The current strategy layer is implemented in `backend/app/creative_engine/strategy.py`. `derive_website_strategy(profile)` reads existing profile attributes and returns typed signals for business model, audience emphasis, conversion journey, requested action, proof/content needs, product complexity, trust requirements, and unknowns. A signal links to its source profile attributes and preserves whether those attributes were user-provided, inferred, or unknown. Its confidence is a cautious rule label, not a calibrated probability. No external website is fetched and no brand-specific evidence is inferred from design-knowledge retrieval.

`reasoning.py` uses the strategy together with actual positioning, differentiators, audience, and product/service fields to shape candidate concept, layout, and UX. `blueprint.py` uses the same interpretation to prioritize homepage content and select page purpose, section selection, and route interactions. Industry plans remain as secondary planning defaults; the business-specific signals can specialize their page choices. When source inputs do not distinguish an appropriate strategy, deterministic alternatives remain provisional and unknowns stay visible.

Run the focused strategy checks from `backend/`:

```powershell
..\.venv\Scripts\python.exe -m unittest tests.test_industry_intelligence -v
```

This covers the 20-case synthetic planner checks, all eight committed real-brand briefs, Linear/Jira and Duolingo/Coursera contrasts, and counterfactual changes to audience, model, goal, complexity, and trust requirements. The human evaluation packet remains the required source for subjective fit; its ratings are pending.
