# Creative Reasoning Evaluation

## Milestone 12 end-to-end quality benchmark

The current full-pipeline eight-company evaluation, named structural/provenance checks, pairwise diagnostics, deterministic report, and current limitations are documented in [END_TO_END_CREATIVE_QUALITY_BENCHMARK.md](END_TO_END_CREATIVE_QUALITY_BENCHMARK.md). The machine-readable run is `data/benchmarks/end_to_end_quality_report.json`. It passed 136/136 automated checks and both required contrasts; human aesthetic and usability assessment remains pending.

## Milestone 10 strategy regression report

### Method

`evaluate_real_brand_strategies(db)` in `backend/app/creative_engine/evaluation.py` reads all eight committed briefs from `data/benchmarks/real_brand_cases.json` and generates profiles, directions, and complete blueprints. It reports comparisons across business strategy, audience emphasis, positioning, creative direction, visitor journey, homepage architecture, page selection, section selection, conversion, and interaction requirements. A pair passes only when at least two structural dimensions and four total dimensions differ. Direction names alone cannot pass. The report is deterministic and does not award subjective quality points.

### Contrast results

Before Milestone 10, the committed output snapshot recorded identical direction names and page architecture for Linear/Jira and Duolingo/Coursera. On the current implementation, both required pairs pass the structural threshold:

| Pair | Differing dimensions | Observed structural distinction |
|---|---|---|
| Linear / Jira | 8 of 10 | Linear receives specialist workflow and product-depth hierarchy with `/specialist-workflows`; Jira receives cross-role use-case routes with `/team-use-cases`. Homepage hierarchy, page and section selection, and route interactions differ. Both conversion actions classify as guided discovery, and both model classifications remain broad and shared. |
| Duolingo / Coursera | 9 of 10 | Duolingo receives a learner-oriented programs and learning paths page (`/programs`); Coursera receives programs and audience routes (`/programs-and-audiences`) with separate learner/organization framing. Homepage hierarchy, page/section selection, route interactions, and conversion intent differ. Business-model classification remains broad and shared. |

The evaluator compares generated fields from all eight cases but applies required contrast pass criteria to the two pairs above. The six other records are included in every run as regression coverage; their presence is not a claim that every pair is distinct or high quality. Run the full deterministic comparison with the test suite below or call `evaluate_real_brand_strategies()` from a database session. Case-level results use the committed briefs and are not written back to generated snapshots.

### Counterfactual coverage

`test_counterfactual_strategy_sensitivity` holds a synthetic business stable while changing (1) target audience, (2) business model, (3) primary goal/action, (4) product complexity language, and (5) trust-sensitive language. It asserts a corresponding strategy signal changes and that user-provided provenance/source attributes remain recorded. Existing audience contrast tests also verify selected direction and page-section changes. These are deterministic policy-sensitivity checks, not evidence that the inferred audience or complexity is factually correct.

### Interpretation, limitations, and ranked follow-up

1. **Improve deterministic reasoning (highest expected impact):** continue extending counterfactual coverage and add stronger distinctions for product adoption stages, pricing/transparency needs, and evidence requirements. Current labels and lexical triggers are heuristic; ambiguous phrasing can still collapse distinct businesses or over-classify them.
2. **Improve reviewed knowledge (high impact after review):** curate and approve sourced patterns for audience tasks, model-specific decision friction, trust evidence, and learning/product journeys. Current benchmark runs use no brand-specific source evidence; provenance links and uncertainty labels do not make these strategic inferences source-validated.
3. **Independent human review (required before quality claims):** have reviewers score the blinded Milestone 9B packet and capture concrete disagreements. Human scores remain pending; this report contains no invented reviewer identity, score, or quote.
4. **Future LLM (later, conditional):** consider only after deterministic and reviewed-knowledge evaluation identifies ambiguity that needs synthesis. It is not implemented, required, or evaluated in this milestone; any future use needs validation, provenance, privacy, and cost gates.

Automated contrasts now detect structural variation where the prior benchmark found duplication. They cannot determine whether either new strategy is appropriate, whether inputs are comprehensive, or whether design would work with actual visitors. The benchmark input snapshots are unchanged, the generator remains deterministic, and Milestone 9B independent human ratings are still explicitly **pending**.

## Evaluation layers through Milestone 7

Keep the results below separate: the earlier 16-case direction evaluation checks deterministic behavior and contrast; Milestone 6 generates 20 complete blueprints across 12 heuristic categories and checks five structural contrasts; Milestone 7's `test_evidence_curation` suite validates migration/data handling, provenance and approval gates, pending/hypothesis exclusion, and pattern impact using explicitly synthetic test fixtures. None measures factual correctness, source authority, creative quality, conversion, clinical/legal compliance or accessibility conformance. The eight researched records and three pilot profiles remain pending human review and are not represented by synthetic test fixtures.

## Purpose and limits

`backend/app/creative_engine/evaluation.py` provides a repeatable deterministic evaluation over fictional briefs. It checks properties ordinary code can verify. It does **not** claim to measure creativity, brand suitability, likely conversion, accessibility conformance, or business success. Those require structured human review and, later, product testing.

Run the suite from `backend/` with:

```powershell
..\.venv\Scripts\python.exe -m unittest tests.test_creative_engine
```

The full backend gate remains:

```powershell
..\.venv\Scripts\python.exe -m unittest discover -s tests
```

## Fictional evaluation cases

The fixture set contains 16 fictional businesses, defined in `FICTIONAL_CASES` in the evaluation module:

| Case | Industry/context | Contrast or property exercised |
|---|---|---|
| furniture-premium | Handmade premium studio | Supplied visual identity; craft positioning |
| furniture-modular | Affordable modular manufacturer | Same industry, practical price/configuration positioning |
| watch-collector | Independent mechanical watchmaker | Collector audience and appointment goal |
| watch-gift | Watch retailer | Similar products, gift audience and ecommerce goal |
| learning-technical | Certification platform | Technical/professional learning position |
| learning-playful | Children's reading game | Playful learner experience |
| learning-formal | Professional training institute | Formal institutional audience and proposal goal |
| coffee-premium | Small-batch roaster | Specialty audience and subscription goal |
| coffee-accessible | Household coffee subscription | Different audience and convenience position |
| health-clinic | Neighborhood dental clinic | Local appointment flow |
| security-b2b | Cybersecurity consultancy | B2B risk audience and assessment goal |
| nonprofit-conservation | Conservation nonprofit | Community participation goal |
| hospitality-farm | Farm stay | Booking goal |
| manufacturing | Industrial sensors | Technical product discovery |
| sparse | New local service | Unknown industry, audience, positioning and goal |
| uncertain-conflict | Service company | Conflicting animation preference and restriction |

## Automated checks and pass criteria

Each case verifies that at least two candidates are returned; every decision evidence ID exists in the returned evidence pack; explicitly supplied audience remains user-provided; absent audience remains unknown; a sparse brief does not receive an unsupported recommendation; and contradictory motion constraints are surfaced and prevent a recommendation. Two cross-case checks verify different direction identities for the furniture positioning contrast and technical versus playful learning cases. The evaluator also runs twice and compares results for deterministic stability in the unit test.

Current implementation result: all 16 fictional cases pass all automated checks; both contrastive checks pass. The evidence database in the automated evaluation fixture is empty, so evidence-link integrity is exercised while real content relevance is separately tested with curated approved/pending fixtures in the Creative Engine tests.

The suite does not compare string similarity as a creativity score. It does not claim that all 16 direction outputs are aesthetically good. All cases use rule-based outputs and the mock/no-network path.

The `POST /api/v1/creative/blueprint` API tests also generate complete blueprints for ten fictional businesses and verify deterministic responses, explicit direction selection, invalid input handling, approved-only evidence references, constraints, evidence integrity, and that no knowledge records are created or changed. This is structural/regression coverage; the ten outputs have not yet received human rubric scores.

The retrieval relevance gate has a second synthetic suite with ten contexts (premium/affordable products, healthcare, education, hospitality, nonprofit, B2B technology, local service, creative agency and subscription). Each case tests a relevant approved item against high-keyword-score wrong-industry and wrong-category items plus draft, pending, rejected and archived records. Identical runs must preserve ordering. The suite validates the deterministic gate, not factual correctness or semantic entailment.

Milestone 6 adds `evaluate_industry_blueprints(db)`, which generates complete blueprints for 20 fictional briefs across all 12 initial planning categories. Each report row includes case ID, supplied industry/model/audience, selected direction, pages and purposes, section categories, user journeys/actions, trust requirements, content hierarchy, interaction approach, evidence references, completeness, check results and limitations. Five explicit contrasts cover clinic vs hospital, self-paced vs live tutoring, premium vs affordable watches, enterprise security vs consumer productivity software, and fine dining vs quick-service food. A contrast only passes when structural section selection and primary actions differ plus at least one other measured dimension; selected-direction and philosophy changes are recorded as supporting metrics, so direction names alone cannot pass. Per-case checks cover unique slugs, page/section purposes, selected-direction propagation, evidence-pack integrity, accessibility/mobile guidance, action consistency and preservation of unknown audiences.

Run the focused checks with `python -m unittest tests.test_industry_intelligence -v` from `backend/`. The synthetic evaluation is deterministic and deliberately not a creative-quality score. It cannot establish audience truth, legal/clinical compliance, factual accuracy, source authority, successful conversion, or accessibility conformance.

## Human review rubric

Reviewers should assess each output independently on a four-level scale: `Needs revision`, `Partly fits`, `Fits with caveats`, `Strong fit`. Record concrete evidence and avoid a single aggregate score.

| Dimension | Reviewer question |
|---|---|
| Context fidelity | Does each direction use only the supplied facts and preserve inferred/unknown labels? |
| Differentiation | Do the alternatives differ in concept, hierarchy, layout, imagery and interaction, not only style labels? |
| Audience fit | Are audience needs actually supported by the brief, or are they stereotyped/invented? |
| Goal fit | Does the interaction and page strategy support the stated business goal? |
| Evidence quality | Does each cited item substantively support the specific design rationale, with limitations visible? |
| Coherence | Do visual, UX, content and technical recommendations reinforce one another? |
| Accessibility and performance | Are constraints operationally useful, and are claims appropriately limited absent implementation testing? |
| Feasibility and restraint | Is complexity justified by a real user/business need? |
| Uncertainty | Are missing and conflicting inputs clearly surfaced without forced recommendation? |

Capture reviewer rationale and disagreements. Do not average disagreement into a false precision metric. Before using the rubric as a release gate, review the complete 16-case set with at least two reviewers and record the findings here.

## Known evaluation gaps

- The new 12-category planner remains a shallow heuristic layer; aliases and category labels are not a substitute for researched, approved, sourced industry profiles. Unrecognized or sparse briefs still use the general plan and need clarification.
- Approved status and lexical relevance do not establish source authority or claim-level support.
- The evaluator checks structure, provenance, stability and selected contrastive cases, not general design quality.
- No live user study, accessibility audit, browser/performance measurement or conversion experiment has run.
- There is no calibrated confidence score; current confidence labels are cautious rule outputs, not probabilities.
