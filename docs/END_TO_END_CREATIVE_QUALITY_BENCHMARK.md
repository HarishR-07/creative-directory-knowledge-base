# End-to-end Creative Quality Benchmark

## Purpose and scope

Milestone 12 evaluates the existing deterministic pipeline from the committed eight-company benchmark inputs through brand profile, typed strategy, creative directions, selected direction, website blueprint, and design system. It adds no external calls, paid services, or network-dependent tests. The company inputs in `data/benchmarks/real_brand_cases.json` are preserved.

This is an automated structural and provenance regression benchmark. It is not a measure of aesthetic quality, customer fit, factual truth, accessibility conformance, usability, conversion, or business outcomes. Human scores in `data/benchmarks/human_scores.json` remain `pending_independent_review`; the blinded Milestone 9B packet is unchanged.

## Reproduce

From `backend/`, using the project environment:

```powershell
..\.venv\Scripts\python.exe scripts\run_real_brand_benchmark.py
..\.venv\Scripts\python.exe scripts\run_end_to_end_quality_benchmark.py
..\.venv\Scripts\python.exe -m unittest discover -s tests -p test_industry_intelligence.py -v
```

The first command refreshes the full generated output snapshot at `data/benchmarks/real_brand_outputs.json`. The second writes `data/benchmarks/end_to_end_quality_report.json`, a timestamp-free report containing every case's input, profile, strategy, candidate and selected directions, evidence references, unknowns, assumptions, complete blueprint, design system, and named check results. The report includes the SHA-256 digest of the benchmark input file. Each run uses a new disposable in-memory SQLite database; public source URLs are not fetched and are not loaded as approved knowledge.

## What is measured

Each case has 17 explicit checks:

1. User-supplied audience survives profile generation with its provenance.
2. Missing information remains unknown.
3. Typed strategy signals carry a value and a recognized provenance label.
4. At least two distinct directions are generated.
5. The selected direction reaches the blueprint.
6. Page slugs are present and unique.
7. Website sections include purpose, key message, and rationale.
8. Direction, blueprint, and section evidence references resolve to returned evidence.
9. Knowledge-supported blueprint decisions cite evidence.
10. The design system contains color and typography tokens.
11. Color roles and values are internally consistent.
12. Typography tokens include usable responsive sizes and line heights.
13. Design-system strategy signals match the derived strategy.
14. Design-system decisions have recommendations and rationales.
15. Decisions carry source attributes, evidence references, or explicit assumptions.
16. Strategy and design-system unknown lists match.
17. Each case retains its source-reference list and verification-status note.

Contrast reports compare 11 structural dimensions for Linear/Jira and Duolingo/Coursera. They include business-model signal, audience, positioning, direction layout, journey, homepage hierarchy, page and section selection, conversion class, interactions, and design-system component/layout decisions. Pairwise diagnostics inspect all 28 combinations of the eight cases for repeated business-model, audience, conversion, page-architecture, homepage, and component-selection signatures. Cosmetic color or company-name changes do not satisfy these contrast checks.

## Results on the committed implementation

- **8 of 8** cases passed all **17** automated checks: **136 of 136** checks passed.
- Both required contrastive pairs passed the structural threshold.
- Linear/Jira differ on **9 of 11** measured dimensions. Their business-model signal and broad conversion class remain the same.
- Duolingo/Coursera differ on **10 of 11** dimensions. Their broad business-model signal remains the same.
- No two benchmark cases have identical full page-and-section architectures.
- Six of the 28 pairs share the same homepage section hierarchy, showing that homepage composition still repeats across some different businesses.
- No pair shares the same measured component-selection signature after the strategy-specific component recommendation was made explicit.
- The generated design-system typography roles, font families, and color token values remain identical across all eight cases. The engine currently has a consistent baseline system, but this benchmark does not show brand-specific typography or palette decisions.
- All eight cases return **zero approved evidence items** because the benchmark uses an empty knowledge database. Reference integrity checks pass, but source-grounded factual accuracy and evidence relevance are not evaluated.

The full machine-readable per-case results are in `data/benchmarks/end_to_end_quality_report.json`. These pass counts describe only the named deterministic checks; they must not be presented as human quality scores.

## Demonstrated weaknesses and priorities

1. **Evidence grounding is unmeasured in this run.** The checked source URLs are research references, not approved evidence. A separate benchmark with human-curated, approved evidence is required to evaluate evidence relevance and claim support.
2. **Typography and base palette do not adapt across the eight brands.** The shared system stack and neutral palette are internally consistent and provisional, but the output lacks evidence of brand-specific typographic or color strategy. Review this in the blinded human packet before expanding deterministic rules.
3. **Homepage hierarchies still repeat.** Six of 28 company pairs share the same measured homepage sections. The full page plans differ, but repeated home composition can still make the first impression generic.
4. **Business-model classification is coarse in the two required contrasts.** Linear and Jira both resolve to recurring software; Duolingo and Coursera also share a broad recurring-software signal despite materially different marketplace and consumer-learning contexts. Improve deterministic classification with explicit counterfactual tests and reviewed domain knowledge.
5. **Automated validity is not user validation.** No actual rendering, accessibility audit, usability session, conversion experiment, or independent aesthetic scoring occurred.

Near-term work should prioritize deterministic model and journey distinctions, followed by curated approved evidence. Brand-specific visual policies should be evaluated with human explanations before adding more heuristics. A future LLM is not justified by these results alone and remains out of scope.

## Human evaluation and limitations

Independent reviewer identities, scores, explanations, and disagreements have not been supplied. Human evaluation remains pending; no aesthetic or usability score is inferred from the automated report. Reviewers should continue using the blinded Milestone 9B packet and must keep its sealed answer key closed until independent ratings are recorded.

Eight brief summaries and two required contrasts form a small diagnostic sample. Company descriptions may be promotional or incomplete. Heuristic strategy labels are interpretations of the supplied benchmark input, not validated customer research. The report can reveal structural repetition and broken provenance/reference invariants; it cannot establish whether a recommendation is appropriate or effective.
