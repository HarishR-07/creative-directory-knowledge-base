# M21 benchmark methodology and results

## Scope

The runner uses the real direction, blueprint and integrated recommendation services with a freshly seeded in-memory SQLite database. It does not approve records or load synthetic fixtures. A–C reuse the exact starter request brands from the practical test. D–I are new hypothetical briefs. The first returned direction is explicitly selected for each blueprint.

Run from backend with `python -B scripts/evaluate_m21.py --output knowledge/m21/benchmark_results.json`. The JSON contains the actual outputs, missing domains, status, evidence counts and structural diagnostics. Diagnostics are not quality ratings.

## Preliminary assessment

The baseline A–C ratings are copied unchanged from the original practical test. M21 ratings below are an unblinded assistant assessment of the produced plans, on a 1–10 scale. They are provisional judgments and have no independent human review. The baseline and new ratings use different evaluators, so differences do not establish measured improvement. Independent designers must assess both outputs using the same rubric before the milestone can claim quality gains.

A score of 1 means unusable, 5 means a draft needing substantial review, and 10 requires exceptional demonstrated fit. Missing approved knowledge limits evidence, technical and spatial scores. No rendered output or actual assets were evaluated.

| Dimension | Baseline A / B / C | M21 A | B | C | D | E | F | G | H | I |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Business understanding | 6 / 6 / 6 | 7 | 7 | 7 | 6 | 6 | 6 | 6 | 6 | 6 |
| Audience relevance | 5 / 5 / 5 | 6 | 6 | 6 | 5 | 5 | 5 | 5 | 5 | 5 |
| Originality | 4 / 4 / 4 | 5 | 5 | 5 | 4 | 4 | 4 | 4 | 4 | 4 |
| Typography | 3 / 3 / 3 | 5 | 4 | 5 | 3 | 3 | 3 | 3 | 3 | 3 |
| Visual coherence | 5 / 4 / 4 | 6 | 6 | 6 | 4 | 4 | 4 | 4 | 4 | 4 |
| Motion suitability | 4 / 4 / 4 | 5 | 5 | 5 | 4 | 4 | 4 | 4 | 4 | 4 |
| Interaction quality | 5 / 5 / 4 | 6 | 6 | 6 | 5 | 5 | 5 | 5 | 5 | 5 |
| 3D suitability | 4 / 4 / 4 | 4 | 4 | 4 | 4 | 4 | 4 | 4 | 4 | 4 |
| Accessibility | 5 / 5 / 5 | 5 | 5 | 5 | 5 | 5 | 5 | 5 | 5 | 5 |
| Technical feasibility | 5 / 5 / 5 | 5 | 5 | 5 | 5 | 5 | 5 | 5 | 5 | 5 |
| Explainability | 3 / 3 / 3 | 4 | 4 | 4 | 3 | 3 | 3 | 3 | 3 | 3 |
| Practical usefulness | 5 / 5 / 4 | 6 | 6 | 6 | 5 | 5 | 5 | 5 | 5 | 5 |

A proposes a project index, plan/detail sequence, Source Serif 4 display and an earth accent. B proposes a workflow-led sequence, Source Sans 3 and a blue-green accent. C proposes property and room comparison, booking entry, Source Serif 4 and a green accent. Each font is a proposal requiring asset review. These are distinct planning hypotheses, with no approved supporting records.

D education, E healthcare, F professional services, G ecommerce, H creative studio and I finance retain generic legacy design-system guidance. Their selected directions differ, but their typography remains system-ui. Their new research proposals have not been approved or imported.

## Coverage and limits

The seeded catalogue contained 48 sources, 41 pending knowledge items and 61 pending design records. Across the nine briefs, zero blueprint decisions had direct approved support and zero integrated spatial recommendations were selected. All nine integrated results lacked a supported capability declaration for the visual engine. The runtime does not infer capabilities. The spatial fallback remains 2D guidance.

The original three demonstrate specific differences in the proposed plans. Approved evidence coverage and designer-rated improvement remain unproven. Reviewers should compare both versions blind, inspect source entailment and record asset, accessibility and implementation concerns.
