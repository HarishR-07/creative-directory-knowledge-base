# API plan

### Implemented endpoints

- `POST /api/v1/creative/brand-profile` returns `brand_profile.v2`: typed profile attributes distinguish user-provided facts, system inferences and unknowns; retrieved approved design knowledge is returned separately and never treated as a fact about the brand. No brand-specific source fetching or persistence occurs. Consumers expecting the earlier `brand_profile.v1` response need to update to the v2 attribute shape.
- `POST /api/v1/creative/directions` accepts a `creative_brief.v1` request and returns `creative_directions.v1` with deterministic candidate directions, decision objects, qualitative comparison and either a provisional recommendation or `needs_more_information`. Evidence candidates must be approved, classified (hypotheses are excluded), source-backed and pass category/topic/context relevance. Evidence entries include the class, item-level source locator, URL and available metadata. A decision is labeled as a system interpretation unless an approved structured profile pattern actually changes that decision; evidence IDs and limitations remain attached. Ranking values are retrieval signals, not probabilities; metadata completeness is not source authority and does not prove claim entailment. No persistence, external provider calls or URL fetching are used.
- `POST /api/v1/creative/blueprint` accepts `website_blueprint_request.v1` with a brand brief, optional previously returned profile/directions, optional explicit direction ID, preferences, constraints and instructions. It returns `website_blueprint_response.v1`: profile, selected direction, approved evidence and a structured multi-page `website_blueprint.v1`, including additive `design_system.v1` tokens and patterns, plus page and section plans, navigation, UX/content, responsive, accessibility/performance, implementation guidance and completeness gaps. Supply `selected_direction_id` when comparison has no recommendation; otherwise the endpoint returns HTTP 409 (`direction_selection_required`) and never silently chooses. A direction/profile snapshot that does not match deterministic recomputation returns 422 (`blueprint_input_mismatch`). Invalid request fields return FastAPI validation errors (422). The request is recomputed and checked, not persisted; no URL is fetched and no external/paid AI provider is called. Colors, typography and component patterns are explicitly labeled with provenance and rationale. Pairwise contrast ratios are guidance, not a compliance verdict. See the endpoint example below.

- Health (`GET /health`).
- Single-admin bearer-token login.
- Source registration/listing.
- Knowledge create/list/detail/update and review decisions. The authenticated list endpoint accepts `review_status`, `category`, `industry`, `source_id`, `q`, `page` and `page_size` (maximum 200), and returns `{items,total,page,page_size,pages}`. The authenticated detail endpoint returns `{item,source,facets,reviews}`. Records accept optional `evidence_classification` and `source_locator`; approving requires a rationale, explicit source/claim/classification/limitations confirmations, and (except hypotheses) a classification and registered source URL. Review statuses are `draft`, `pending_review`, `research_required`, `approved`, `rejected` and `archived`. Research-required means more evidence is needed; archived is the revocation state for previously approved material and may be returned to pending review for a new explicit review. Rejected/archived/research-required items are never eligible for retrieval. A status change away from approved removes chunks and embeddings. Every decision creates review history and an audit event with actor, transition, note and confirmations.
- Authenticated bounded CSV/JSON knowledge imports (up to 500 records; CSV body capped at 2 MB) with duplicate/source validation and row-level issues.
- Approved knowledge CSV export.
- Deterministic color contrast calculation for opaque `#RRGGBB` foreground/background pairs.
- Administrator-supplied text ingestion tied to a registered source, with job status and idempotency support.
- Approved-only keyword/hybrid search with category, industry, technology, and limit filters.
- Knowledge facet updates for industry, business model, audience, user task, technology and tags; plus an embedding-generation endpoint that requires a registered provider.
- Authenticated dashboard overview counts, catalogue views, recent ingestion jobs and audit activity (`GET /api/v1/dashboard/overview`, `/catalogue?collection=…`, `/jobs`, `/recent-audit`). These are read-only projections over the existing tables.

### Planned endpoints and capabilities

- Technology catalogue and comparisons.
- Knowledge archive and richer industry/technology/category filters.
- Source-version browsing and background CSV/JSON import jobs.
- URL/document extraction with verified SSRF protections.
- Dashboard review queue and multi-user access control.

### M20 motion, interaction and experience endpoints

M20 adds authenticated `POST /api/v1/motion/recommend`, `POST /api/v1/interaction/recommend`, `POST /api/v1/spatial-storytelling/recommend`, and `POST /api/v1/experience/composition`. These accept `m20_request.v1` with a structured business context, declared engine capabilities, target device, performance budget, interaction needs and reduced-motion preference. Each response is `m20_recommendation.v1` and includes status, selected approved candidate where available, rationale, accessibility, performance, responsive behavior, limitations and evidence-bearing record provenance. `prefer_2d` is an explicit spatial approach; the response carries the alternative and explains when a 3D candidate is unsuitable or unsupported.

`POST /api/v1/creative/experience` accepts `integrated_experience_request.v1`, containing an M18/M19 `visual_direction_request.v1` and an M20 request with matching context. It returns `integrated_experience_result.v1`: the existing visual direction result, four M20 decisions, cross-domain checks and conflicts. Mismatched briefs return a policy-restricted result. Partial results and insufficient approved knowledge remain explicit. These endpoints use the shared `/api/v1/visual/proposals` and review workflow; all recommendations retrieve only records with valid approved review attestations. The M20 contracts are stored in the existing design-intelligence JSON record envelope, so M20 does not add a database migration.

Administrative writes must require authentication and authorization. Validate all request bodies with Pydantic and return stable error formats. Never expose secrets, raw internal exception details, or unreviewed knowledge through the future consumer retrieval API by default. Add OpenAPI documentation through FastAPI and keep this file aligned when endpoints are implemented.

#### Complete website blueprint example

```json
{
  "schema_version": "website_blueprint_request.v1",
  "brand": {
    "name": "Bright Acorn",
    "business_description": "Playful reading games for children",
    "industry": "Education",
    "target_audience": ["Children and parents"],
    "objectives": ["Start a trial"],
    "desired_action": "Start a trial"
  },
  "selected_direction_id": "playful-learning",
  "constraints": ["No animation"],
  "additional_instructions": "Use only verified curriculum and outcome claims."
}
```

The response contains `brand_profile`, `selected_direction`, `evidence` and a complete `blueprint`; the blueprint includes an executive summary, visual strategy, legacy color and typography fields, additive `design_system.v1`, page/section details, navigation/footer, conversion journey, storytelling/assets, motion, responsive/accessibility/performance guidance, implementation notes and missing-information/review items. The nested design system records strategy signals, semantic color tokens, responsive typography roles, layout scales, selected component and interaction patterns, asset guidance, per-area decisions, contrast results and review requirements. It is additive to the existing response fields; clients that reject unknown object properties should allow the new `design_system` field. The returned values are deterministic for the same brief and database snapshot. The current engine is a rule-based prototype and does not render a website or promise production-ready creative quality.

The blueprint planner uses explicit industry, business-model and audience details to select provisional page/section archetypes. The design-system layer consumes the typed M10 strategy and selected direction; it does not use pending palette/example records as trusted recommendations. User-supplied colors retain their provenance; inferred accent colors are provisional. `completeness.industry_planning` states the recognized category and heuristic basis; it does not represent a verified business fact or sourced industry rule. If the context is unknown, the planner retains the general structure and reports the missing information. The selected direction ID, visual philosophy and design-system evidence references are checked against the generated blueprint; duplicate page slugs are rejected. Response envelope versions remain stable; the nested design system carries its own `design_system.v1` schema version. The blueprint remains stateless.

The application rejects request bodies larger than 2 MB before buffering them, including chunked bodies. Interactive docs and the OpenAPI document are disabled when `APP_ENV=production`.

Current knowledge import routes accept JSON objects or UTF-8 CSV text, not multipart file uploads. Imported records remain pending review unless an allowed draft status is explicitly supplied. Export includes approved records only. Administrative routes require the configured admin bearer token.

`POST /api/v1/colors/contrast` computes the WCAG contrast ratio in code. It returns a numeric ratio only; callers must select the applicable WCAG criterion and text-size context rather than treating the ratio alone as an accessibility verdict.

`POST /api/v1/ingestion/manual-text` accepts a registered `source_id`, title, category, summary, and a bounded text excerpt. It may also accept `evidence_classification` and `source_locator`; these remain optional until human curation. It stores a content hash and source version, creates a knowledge draft pending human review, and records audit events. An optional `Idempotency-Key` header makes request retries safe. Identical source content is reported as a duplicate; a matching title with different content is flagged as a possible conflict and does not create another knowledge item. `GET /api/v1/ingestion/jobs/{job_id}` returns the stored job result. These endpoints do not fetch the source URL or call an AI provider.

`GET /api/v1/search` returns approved knowledge only. Without a registered embedding provider it performs keyword search. With a provider registered under `EMBEDDING_PROVIDER`, it combines keyword and vector rankings with reciprocal-rank fusion. Industry and technology filters use explicit knowledge facets. `PUT /api/v1/knowledge/{item_id}/facets` sets industry, business-model, audience, task, technology and tag facets. Creative evidence retrieval applies stricter source/classification filters than general administrative search.

`POST /api/v1/knowledge/{item_id}/embeddings` chunks and embeds approved knowledge only. It returns HTTP 503 when no provider is configured/registered; no provider is included by default, so no metered API calls occur. Editing approved content or facets returns the item to `pending_review` and deletes its old chunks/embeddings.
