# Milestone 15 Independent Human Evaluation Protocol

## Purpose

Compare two anonymised outputs for each of the eight unchanged real-brand benchmark briefs. One candidate is the committed Milestone 12 baseline; the other is the Milestone 14 pipeline reproduced from commit `a406f297e448523426023fbb8a1b8f3839a55a0f`. Reviewers receive no mapping or chronology. The evaluator-only mapping is stored separately at `data/evaluations/m15/version_mapping.json` and must not be distributed with the reviewer packet.

## Reproducibility and input parity

Run from `backend/`:

```powershell
..\.venv\Scripts\python.exe scripts\prepare_m15_human_evaluation.py
```

The preparation script checks that the committed M12 and M14 reports have the same input digest, regenerates the current pipeline with the existing deterministic evaluator, and verifies all eight inputs, strategy signals, selected directions, design systems, and blueprint architecture projections against the committed M14 report. It stops on mismatch. It reads the old reports and does not rewrite them. The M14 report contains only a blueprint-architecture projection rather than each complete blueprint; reviewer-facing full profiles, directions, and blueprints are therefore regenerated from the deterministic evaluator at the recorded M14 engine commit, with the available report fields and architecture projection checked case by case.

The fixed seed recorded in the evaluator manifest determines case order, A/B assignment, and within-case presentation order. The two known contrastive pairs use one consistent candidate mapping within each pair, and opposite mappings across the pairs; the remaining four cases are balanced so each system is A exactly four times. Four cases present A first and four present B first. The seed and mapping are evaluator-only.

The reviewer packet redacts company names and source URLs from the brief and generated profile/output text. It omits evaluation checks, automated scores, and source-key metadata. Generated profiles, all creative directions, and the full website blueprints remain available. Each file contains an anonymous brief and the two candidates in their assigned display order. Reviewers could recognize a company from its public business description; the protocol does not claim perfect identity concealment.

## Reviewer procedure

1. Give each reviewer the contents of `data/evaluations/m15/reviewer_packet/` and a separate copy of `scorecard_template.json`. Do not share `version_mapping.json`, `evaluation_manifest.json`, or any evaluator report.
2. Ask reviewers to work independently. They should not search company identities or compare notes before returning a completed scorecard.
3. Review each anonymous brief and both candidate profiles, direction sets, and blueprints. Score A and B independently using the enclosed rubric. Add short, specific reasoning, plus strengths, weaknesses, and major problems.
4. Choose A/B/Tie/Cannot Judge for each case. Complete both cross-business contrastive forms for every required dimension and candidate.
5. Reviewers may use a self-chosen identity or anonymised reviewer ID. Do not assign an ID on a reviewer's behalf. Missing answers remain missing; use N/A only when the criterion does not apply.
6. Return the completed JSON separately. The evaluator validates and stores actual submissions under `data/evaluations/m15/scorecards/`. Keep each submission immutable after receipt; corrections should be returned as a clearly identified replacement.
7. Only after independent submissions are locked may the evaluator open the mapping, aggregate scores, and discuss disagreements.

## Scorecard validation and aggregation

Run from `backend/`:

```powershell
..\.venv\Scripts\python.exe scripts\aggregate_m15_human_evaluation.py
```

The tool validates scorecards marked `submitted`, rejects ratings outside integer 1–5 or `N/A`, and ignores the blank template. It reports mean, median, 1–5 distributions, N/A and missing counts, pairwise preferences, per-case comparisons, and exact/within-one reviewer agreement indicators. Written comments are retained verbatim as reviewer-attributed themes/examples; the utility does not classify them or claim consensus. A sample warning is emitted for fewer than two reviewers. No statistical significance is calculated.

## Files and blinding boundary

- Reviewer-facing materials: `reviewer_packet/README.md`, `rubric.md`, `scorecard_template.json`, and `case-01.md` through `case-08.md`.
- Evaluator-only material: `evaluation_manifest.json`, `version_mapping.json`, submitted scorecards, and `evaluation_report.json`.
- `docs/HUMAN_EVALUATION_RESULTS.md` records participation status and only actual results after submissions.

Do not mark the work human-validated until real independent submissions have been received, validated, and reported.
