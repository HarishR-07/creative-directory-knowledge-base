# M21 Phase Zero — Creative Intelligence Quality Audit

## 1. Executive findings

**Verified scope.** The audit used the dedicated checkout at `C:\\Users\\HARISH\\Projects\\CreativeDirectory-M20`, branch `codex/m20-motion-3d-intelligence`, HEAD `803ec09e40670c2b1bc4a482076e963d15d6efc0`. The working tree already contained the untracked practical-test report and six output JSON files. They were preserved.

The practical test demonstrates two different products. The legacy direction/blueprint API can produce a structured proposal with no evidence references. The integrated M18–M20 service abstains when approved, valid records are absent. All three starter-catalogue briefs produced `insufficient_approved_knowledge` in the prior test. The synthetic CI catalogue yielded a partial SaaS visual/motion/interaction selection, with test-only sources, and no complete integrated result. These are evidence of coverage and composition limits, not proof that retrieval is generally broken.

The principal issue is the lack of reviewed, sector-specific, interconnected knowledge. A second issue is a legacy proposal path that can look complete despite missing evidence. The current frontend is an authenticated internal dashboard with separate previews. It lacks a single customer brief, direction selection and blueprint export journey. This audit proposes a staged, evidence-preserving path forward.

**Method and limits.** Read the M20 final and architecture reports, the practical test and its JSON outputs, M18/M19 final reports, the architecture documents, seed files, service code and existing tests. Queried only the two local SQLite files using SQLite `mode=ro&immutable=1` and recorded SHA-256 hashes. No tests, migrations, imports, approvals, seeds or live API requests were run in this audit. No production database or deployment was available for inspection. Source authority and licensing were assessed from stored metadata and code, without independently checking external terms. Historical test outcomes below are attributed to the earlier reports.

## 2. Knowledge inventory

### Checked-in catalogue

| Material | Observed count | Approval and usability |
|---|---:|---|
| `data/seeds/source_catalogue.json` | 48 | Source metadata and URLs. A source entry alone does not approve a claim. |
| `knowledge_starters.json` | 41 | Seed loader creates `pending_review` items with source links and facets. Legacy retrieval requires approved, classified, traceable items. |
| `design_intelligence_starters.json` | 61 | 16 layout, 11 motion, 7 typography, 7 UX, 6 colour relationship, 4 brand, 4 accessibility, 2 colour accessibility, 1 colour system, 1 3D, 1 design reference. The seed loader creates pending records. Legacy domain labels are not interchangeable with validated M19/M20 payloads. |
| `typography_catalogue.v1.json` | 30 | Structured M18 transfer records. The import path creates pending records; asset permissions and review attestations must pass before use. The 7 legacy typography topics above are a separate format. |
| `technology_catalogue.json` | 22 | 20 pending research, 2 pending review. These are reference records, not installed or supported technologies. |
| `industry_profiles.json` | 11 | Three explicitly pending review; eight have no status in the file and loader defaults to pending research. Profile patterns require approved profile and linked relevant approved items. |

Seed files describe proposed knowledge. Their presence does not establish approval, source validity, or suitability. The documented researched pilot adds eight pending evidence items and three pending profiles within the catalogue, not an additional approved corpus. Source records may contain license, revision and verification dates when known. Legacy knowledge has one source link and an item-level locator. Structured visual and typography payloads carry claim paths, citation keys, limitations, confidence and scoped rights.

### Local database observations

| File | Read-only counts | Interpretation |
|---|---|---|
| `backend/.m20-browser-test.db` | 20 approved design records: motion 3, interaction 8, spatial 8, composition 1; 1 source; 20 creation and 20 review events; no knowledge items, technologies or industries | Synthetic browser fixture, source `example.org/visual`. Approval flags represent test setup. |
| `backend/stage-h2-retest.db` | 14 approved design records: palette, layout, art, component, interface, motion, interaction and spatial 1 each, typography classification 3 and font family 3. Two pending knowledge items, 2 sources, 14 creation and 14 review events; no technologies or industries. | Synthetic test data, sources `example.org/visual` and `example.org/typography`. All 14 design records have source IDs. No composition record. |

These files cannot establish the contents of any production database. No authoritative production inventory was available. The M18 final report historically found 30 structured and 7 legacy typography records pending with zero approved typography; M19 historically reported 91 pending design records and 24 approved, 3 pending and 14 research-required knowledge items. These historical snapshots are not current production counts or additive totals. Review flags alone do not establish that a typed record passes the latest attestation, schema and dependency checks.

## 3. Retrieval pipeline analysis

### Legacy profile, direction and blueprint

1. `creative_engine/service.py:understand_brand` maps explicit brief fields to provenance-labelled attributes. Missing fields stay unknown; personality can be inferred from a small lexical cue list. It searches description and industry, up to three hits per query.
2. `creative_engine/evidence.py:retrieve_evidence` uses approved knowledge with a trusted non-hypothesis classification, source URL and locator. `retrieval/service.py:_filtered_items` applies exact optional category and facet filters. `search_knowledge` uses case-insensitive substring matches in title/summary/details, caps the SQL candidates at `max(limit*4, 40)` before Python sorting and optionally fuses a supplied vector provider by reciprocal rank. No provider is passed on this path. This is bounded lexical retrieval, not semantic claim verification. The initial SQL limit has no explicit ordering.
3. `reasoning.py:plan_retrieval` builds at most four deduplicated intents. Direction generation separately queries eight hits per decision category using fixed topic words plus industry, audience and model. `assess_evidence_relevance` requires approved status, recognized classification, non-hypothesis, HTTP(S) source, locator, category terms and up to two overlapping topic tokens. Existing industry, audience and model facets must match through exact, alias or limited containment rules. Missing facets permit general guidance. Metadata and overlap add ordering points; source metadata completeness is not source authority.
4. `reasoning.py:_build_candidates` selects authored industry pairs and lexical strategy variants. An approved industry-profile pattern can replace a decision only with matching context and approved referenced evidence. Otherwise decisions are `system_interpretation`; attaching relevant general evidence does not prove the recommendation. The comparison recommends the first candidate only when target audience, goals and positioning are user-provided and no profile conflicts exist. The three practical briefs lacked positioning, so selection was required.
5. `blueprint.py:build_website_blueprint` regenerates and verifies the profile/directions, chooses the supplied or recommended ID, then assembles pages and decisions. `design_system.py:build_design_system` supplies provisional defaults and cue-based accent/type choices. Validation checks IDs against the evidence pack and checks structural consistency. An empty ID set passes the subset check. Optional M18/M19 results are returned separately, and a visual reference is added only if selected. There is no mandatory evidence-backed completeness gate on the legacy blueprint.

### M18 typography

`creative_engine/typography.py:request_from_brief` fills missing context from explicit brand fields. `typography_intelligence/catalogue.py:_load` reads approved typed records with the latest unambiguous review event, reviewer, note and required confirmations. It parses and validates linked dependencies to a fixed point. `_evidence` projects claim-level citations and distinguishes hypotheses, judgments and documented facts.

`eligibility.py:_evaluate_asset` checks a specific file's weights, style, format, coverage, axes and licensing. Unknown evidence leads to review, not permission. `_license` considers website, commercial, self-hosting, redistribution and modification needs, plus attribution and conditions. An explicit deployment context is required. Only eligible candidates are scored.

`ranking.py:score_candidate` uses documented role intent, exact normalized purpose/personality/visual signals and a small audience-to-usage mapping. Default point maxima are role 30, purpose 18, audience 8, personality 12, visual 10 and preference 8. Pairing adds approved-pair, contrast and context terms. These are design heuristics, not calibrated quality or confidence probabilities. `pairing.py` requires documented shared script coverage and either approved pairing rationale or evidenced role intent and contrast. `systems.py` uses a supported pair or a shared eligible family, with a default 1.25 scale and 360/768/1200px breakpoints. Missing eligible knowledge returns an explicit status. A single family may be valid and still lack distinctiveness.

### M19 visual direction

`visual_intelligence/catalogue.py:approved_snapshot` reads approved rows plus source and latest review events. It requires a valid transition, note, actor and confirmations, verifies primary-source identity and linked records, and drops invalid dependencies. `service.py:recommend` requires category or purpose, rejects free-text restrictions, applies structured category/purpose exclusions, rights and capability gates, and requires at least one accepted evidence basis. It ranks matched context counts, then stable record ID. Audience/personality/content mismatches generally reduce matches rather than reject a candidate. No numeric confidence threshold or perceptual similarity model is used.

`direction.py:recommend_direction` requires category, description, purpose, audience, conversion, M18 request and declared colour/art/component capabilities. It aligns context, requests M18, selects palette/layout/art/component candidates and stops if a required domain is missing. Requested asset permissions trigger an additional image check. It enumerates bounded combinations, rejecting conflicts in theme/contrast, linked art/layout, component roles and capabilities. Ranking caps context matches at ten and adds coherence/evidence/feasibility/accessibility/brand checks. Performance receives zero without measurement. Human visual coherence remains unknown. Per-domain top candidates can exclude a globally better combination before coordination.

### M20 motion, interaction, spatial and composition

- `m20/core.py` retrieves validated visual records, filters audience, personality, conversion, density and complexity by case-folded exact intersection when both sides provide values, then uses shared eligibility and ordering. Empty metadata is not evidence of fit. Categories and purposes are checked by the shared service. Exact matching is sensitive to vocabulary and pluralization.
- `motion.py` uses the selected technique and adds the recorded reduced-motion alternative. It rejects continuous repetition on mobile after selection, so a lower-ranked bounded alternative may be missed. `interaction.py` filters by exact requested interaction category and returns state, keyboard, focus and feedback guidance.
- `spatial.py` uses a hard-coded category/use-case map, including hospitality architecture/interior. The map has no `architecture` category key. SaaS additionally requires lexical cues such as analytics or data visualization. With constrained budget, mobile constraints, low complexity or missing 3D capability it prefers 2D. It can return a 2D alternative with a selected record; when no relevant record exists it emits generic 2D guidance or insufficiency. The 2D selection branches use `candidate_rows` rather than the full shared eligibility path, so category/purpose and rights/capability checks are not identical to the 3D path. This is a code-review risk requiring targeted tests.
- `composition.py` selects approved ordered beats and flags high-motion conflicts. `integration.py` checks context alignment, combines domain results and reports conflicts. It considers evidence traceability and reduced motion passed when nothing is selected. Such checks describe consistency of available selections and cannot establish completeness. A combined `recommended` status requires all domain statuses to be recommended and no conflicts.

## 4. Root causes ranked by severity

| Severity | Finding | Evidence |
|---|---|---|
| Critical | Approved coverage is absent in the starter path. | Seed loader sets pending status; approved snapshot and M18 loader require valid attestations. All three prior starter responses report insufficiency. |
| High | Legacy output can overstate completeness. | `_validate_blueprint` checks membership, not nonempty evidence; all three explicitly selected blueprints returned 200 with zero evidence IDs. |
| High | Generic type and colour rules dominate when identity is absent. | `_typography_profile` selects Georgia only for a small cue list, otherwise system-ui; `_accent_from_brand` scans ordered cue groups and falls back to one accent. B/C both returned `#9A4D24`; all three used the same type roles. |
| High | No connected customer handoff. | The frontend calls `/creative/experience`; direction selection and `/creative/blueprint` are separate API paths. Optional visual results do not replace the legacy design system unless a supported projection exists. |
| High | Retrieval and ranking can suppress useful evidence. | Lexical candidate cap precedes ranking; exact facet/context matches and sparse structured tags limit recall. A source-backed general item is not proof of sector fit. |
| Medium | Spatial and motion decisions have narrow heuristics. | Fixed use-case mapping, lexical SaaS trigger and post-selection mobile rejection can miss alternatives. The 2D path has different gates. |
| Medium | Cross-domain quality is only partly measured. | M19 checks roles and links; ranking leaves performance unmeasured. Integrated pass checks can be vacuous on absent selections. |
| Medium | No calibrated quality threshold. | Scores order candidates and confidence labels are stored or heuristic. None measures aesthetic fit or actual rendered usability. |

The observed failure in the practical test is lack of approved knowledge. Retrieval recall and heuristic limitations are plausible additional causes with code evidence, but their impact on a representative approved corpus remains unmeasured.

## 5. Evidence and governance

- **Verified in code.** Legacy knowledge search filters `review_status == approved`; creative evidence additionally requires trusted classification, URL and locator. Pending, rejected and archived rows fail that filter. Hypotheses may be stored but cannot support factual evidence.
- **Verified in code.** M18/M19 require approved typed records and latest valid review attestations. The visual snapshot rejects ambiguous latest events, invalid payload envelopes, mismatched source URLs and invalid linked dependencies. Review requires human confirmations; code cannot prove a human actually inspected a source.
- **Verified in code.** M18 asset permission dimensions are separate. Unknown terms do not grant permission. Verified rights require dated official-license citations in visual contracts; requested permissions require verified permission in the shared visual service. The visual service may accept unknown rights when no permission is requested. The M20 spatial 2D branch needs the same gate review noted above.
- **Verified in code.** A cited claim is traceable to a source key and locator, but review and source metadata do not establish entailment or legal validity. Legacy relevance labels distinguish general guidance from direct context. A legacy decision may carry general evidence without proving a brand claim.
- **Observed in prior outputs.** HTTP 200 included `insufficient_approved_knowledge`; explicit legacy selection yielded 200 with zero evidence. The initial unselected blueprint returned 409. A successful HTTP response means the request was handled. Consumers must inspect status, selected records, provenance and completeness.
- **Existing tests inspected, not executed.** `test_typography_intelligence_evaluation.py` covers missing attestation, license states and role evidence; `test_visual_foundations.py` covers evidence and approval; `test_m20_contracts.py` covers pending exclusion and fallbacks; `test_creative_engine.py` covers unapproved evidence, missing evidence and selection; `test_knowledge_quality.py` covers category/topic/facet gates. These are regression specifications and historical results, not new proof of production quality.

## 6. Recommendation quality analysis

The legacy proposal's page paths differ by sector, while its visual tokens are largely fixed. The first matching cue group in `_HUE_CUES` wins without a balanced comparison of all traits. `_typography_profile` provides system-installed stacks, a small serif cue list and a fixed scale. Artistic and sophisticated are not in the display cue set. No brand fonts were supplied. The shared neutral canvas, surface, text and border are hard-coded. Contrast checks on white do not cover every rendered state.

The richer M18/M19 path can choose evidenced families, linked palettes and art when sufficient eligible records exist. It does not invent those records. Its bounded combinations and exact-match signals constrain differentiation. M20 motion and interaction depend on the chosen approved pattern, and spatial uses fixed suitability rules. The synthetic SaaS result selected a test font and achromatic palette; that proves plumbing only. The generic accessibility and performance text is useful as a checklist, with no measured rendering or performance.

The prior blueprint contains structured roles, page sections, assets, validation and decisions. Its proposal labels and missing-information fields help reviewers. It lacks verified project imagery, product proof or booking details and cannot claim usable creative specificity from a successful schema check. A static spatial preview does not demonstrate a live 3D implementation.

## 7. Benchmark gap analysis

The baseline is [the practical test](../product-validation/CREATIVE_DIRECTORY_FIRST_PRACTICAL_TEST.md). The exact human scores below are copied unchanged for comparison. They are not new ratings. Full requests and responses remain in the linked baseline output files.

| Dimension | A | B | C |
|---|---|---|---|
| Business understanding | 6 | 6 | 6 |
| Audience relevance | 5 | 5 | 5 |
| Originality | 4 | 4 | 4 |
| Typography | 3 | 3 | 3 |
| Visual coherence | 5 | 4 | 4 |
| Motion suitability | 4 | 4 | 4 |
| Interaction quality | 5 | 5 | 4 |
| 3D suitability | 4 | 4 | 4 |
| Accessibility | 5 | 5 | 5 |
| Technical feasibility | 5 | 5 | 5 |
| Explainability | 3 | 3 | 3 |
| Practical usefulness | 5 | 5 | 4 |

| Brief | Gap to test | Proposed objective checks |
|---|---|---|
| A — Chennai architecture studio | Work-led portfolio and process-led studio differ in structure. Project authorship, material/detail evidence and local context remain unspecified. | Verify work/service/contact routes, attribution and licensed project assets; require a project-specific rationale or explicit missing-data state. Test 2D plans before optional spatial exploration. |
| B — B2B productivity SaaS | Product system and buyer decision support are relevant, but proof, actual workflows and demo handoff are generic. The synthetic match does not validate real SaaS quality. | Compare workflow and buyer paths against supplied features; verify demo form states, evidence for security claims and measured asset budget. Require an explicit reason to use 3D or abstain. |
| C — boutique luxury resort | Place-led experience and quick-service clarity contrast, but property scenes, availability and booking integration are absent. The second direction may be poorly suited to luxury. | Check property/room/booking paths against verified inventory; validate image rights, alternative text and booking failure states. Test 2D imagery before any optional spatial scene. |

For all three, compare semantic signatures for type, palette, layout, art, motion and interaction with rationale and cited evidence. Test missing/contradictory inputs, approval removal, licensing unknowns and constrained devices. Distinctness alone is insufficient. Obtain independent designer ratings with the same rubric and preserve the original scores and raw outputs. Test cross-domain coherence and export validation separately from HTTP status.

## 8. Proposed M21 architecture

**Recommendation.** Extend the existing modular backend and review workflow with a versioned, framework-independent decision contract. Keep sources, claims, reviewed records, suitability and capability declarations separate. Each decision should include its status, origin, evidence IDs, alternatives, constraints, uncertainty, reviewer and reason for abstention. Preserve a versioned brief and catalogue fingerprint so a result can be reproduced.

1. **Curation.** Create small sector packs of sourced, bounded claims and reusable patterns for architecture, SaaS and hospitality. Record source locator, checked date, license scope, intended audience, exclusions and review history. Keep empirical facts, standards, expert judgment and hypotheses distinct. Human reviewers approve specific claims and dependencies; new or changed material returns to review.
2. **Retrieval.** Build a structured query plan from the brief with explicit sector aliases and audience/task vocabulary. Retrieve approved records by domain, then rank contextual fit and evidence quality with visible component scores. Preserve general matches as general. Evaluate lexical recall before introducing optional local semantic retrieval. Enforce rights and capability gates before ranking every path.
3. **Decision composition.** Assemble multiple compatible candidate sets, with constraint checks across palette, type, layout, art, interaction, motion and narrative. Require a traceable decision for each selected field. Preserve partial results and distinguish proposed defaults from approved recommendations. Return explicit insufficiency when a required decision lacks evidence.
4. **Typography and visual differentiation.** Curate asset-level font coverage, weight, script, licensing and tested pairings. Compare typography against target language and rendering constraints. Use reviewed palette roles, imagery/art direction, layout and exclusions to distinguish directions. Ask for missing brand assets and use accessible provisional defaults only with clear labels.
5. **Experience decisions.** Model user goals and states before animation. Offer reduced-motion equivalents, focus/keyboard behavior, loading and error states. Consider 3D only where spatial understanding improves and declared capabilities and budgets permit it. Carry a 2D alternative and measurable performance assumptions.
6. **Blueprint boundary.** Project the selected integrated decisions into a single schema-versioned blueprint with page/section purposes, token values, asset references, interaction states, provenance and validation results. Separate an evidence-backed ready state from a draft state. Keep consumer adapters outside core reasoning and validate a sample external generator against the schema.
7. **Future research assistant.** A separately authorized tool may propose source-linked drafts for review, with source allowlists, bounded extraction, deduplication, audit history and no approval rights. Treat retrieved content as untrusted. No paid service, GPU or automatic publication is required.

## 9. Proposed stages and measurable acceptance criteria

| Stage | Deliverable | Acceptance criteria |
|---|---|---|
| A — Inventory and rubric | Read-only coverage map and frozen evaluation set | Account for every seeded domain/status and source link. Preserve all 36 baseline scores and three original requests. Identify missing approved coverage explicitly. |
| B — Reviewed sector packs | Human-reviewed candidate corpus and provenance | For each of the three sectors, reviewers approve at least two genuinely different direction candidates with linked source claims, exclusions and license states. Zero pending records appear as approved; changed claims require re-review. |
| C — Retrieval and gates | Explainable candidate retrieval | On a labelled held-out set, report recall at 5 and precision at 5 per domain and sector. Target recall at 5 of at least 0.8 with zero unapproved or rights-ineligible selections. Test aliases, ties, missing facets and alternative fallback paths. |
| D — Design decisions | Type, visual and experience selection | Each eligible brief yields two materially distinct reviewed directions or a reasoned abstention. Every selected claim resolves to a source. Verify script/permission gates, contrast pairs, keyboard and reduced-motion alternatives. Check 3D only with justified use and capability; otherwise produce 2D. |
| E — Blueprint integration | Versioned integrated export and guided UI | All three briefs complete brief → choice → export or show actionable gaps. Validate every export against the schema and one independent consumer. No ready status with missing required evidence. Confirm no invented assets or claims. |
| F — Independent evaluation | Designer review and performance checks | Blind-review the three baseline and revised outputs using the unchanged rubric. Publish per-dimension scores and disagreements. Require improvement in typography, explainability and usefulness without accessibility regression before broader rollout. Measure representative payload and interaction budgets on target devices. |

These thresholds are proposed acceptance targets. Reviewers should agree on labelled cases, measurement methods and budgets before implementation. Synthetic fixtures remain useful for deterministic regression checks and cannot satisfy the human-review gates.

## 10. Risks and dependencies

- **Coverage and reviewer time.** Reliable sector packs need source access, domain expertise and independent review. Avoid bulk approval to meet numeric targets.
- **Licensing and access.** Font, imagery and redistribution rights vary by asset and deployment. Unknown terms must remain unknown. Do not bundle assets without permission.
- **Vocabulary and ranking.** Exact strings can miss equivalent concepts. Aliases can also overgeneralize. Use positive and negative cases, and monitor false matches.
- **Evaluation bias.** Three briefs are a small sample and subjective scores vary. Add held-out briefs and independent reviewers before claiming quality gains.
- **Compatibility.** Existing API consumers may rely on legacy draft behavior. Version the new ready/draft contract and test adapters before changing defaults.
- **Performance and accessibility.** Static checks cannot establish actual rendering, keyboard usability or device performance. Require target-device measurements and human review.

## 11. Explicitly out of scope

No implementation, application changes, database mutation, migration, review decision, bulk insertion, dependency upgrade, paid API, LLM service, GPU, external deployment, commit or push is part of Phase Zero. No changes to the M20 baseline or existing reports. No live 3D renderer or automatic approval is proposed for this audit.

## 12. Audit integrity

The original OneDrive checkout was never opened or modified. The audit used only the dedicated repository and read the supplied request attachment. The expected branch and HEAD were confirmed at start. The only new intended file is this document. Existing untracked practical-test files were left intact. No application code or database was changed. SQLite hashes are recorded below for repeatable verification.

- `backend/.m20-browser-test.db` — `42e41d585e09d8ee69036f183f40a1d9fa61e530fa0e5645ef194bf1d9e413fc`
- `backend/stage-h2-retest.db` — `526e09a3fecb5ecc7ee694cd8beb394b27531c131ebc22aab15076d56e6b3107`
