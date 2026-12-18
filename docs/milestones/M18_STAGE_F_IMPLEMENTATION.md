# M18 Stage F implementation

## Preview

The isolated `/typography-preview` page and catalogue link expose an illustrative
preview immediately. An authenticated request to
`POST /api/v1/creative/typography/preview` evaluates approved knowledge through
the Creative Engine interface. The response retains the original decision,
system explanations, recorded script overrides, samples and assessment.
Desktop, tablet and mobile profiles, long text, headings, body, navigation,
buttons, labels, captions, numbers and Latin, Devanagari and Tamil samples are
available for inspection. Horizontal scrolling exposes wider simulated canvases.

The browser uses system fonts exclusively. Selected assets are listed as
unrendered, and the interface labels both illustrative and system fallback
previews. No font files are downloaded or bundled. The local overflow indicator
checks the canvas scroll width. Actual shaping, clipping, wrapping, zoom and
contrast in a target implementation still need human review.

## Evaluation and reproducibility

`typography_assessment.v1` separates technical, evidence, typography,
diversity, engine and accessibility checks. Per-profile checks assess hierarchy,
body size, heading size, line spacing and measure. Heuristics and human-review
items are labelled separately from objective checks. No aggregate accessibility
or visual quality certification is implied.

The versioned dataset contains eight fictional context briefs and four
capability or eligibility failure cases. The runner uses either an immutable,
read-only SQLite connection or a disposable synthetic catalogue with fixed
identities and timestamps. Run from `backend` with the project Python.

```powershell
 .venv/Scripts/python.exe -B scripts/evaluate_typography.py --synthetic
 .venv/Scripts/python.exe -B scripts/evaluate_typography.py --database creative_directory.db
```

The committed `M18_BENCHMARK_SYNTHETIC.json` and `M18_BENCHMARK_EMPTY.json`
contain structured results. Both pass 12/12 expected outcomes. The synthetic
fixture produces three distinct directions. Diversity in the real empty
approved catalogue is unknown. Synthetic reviews are confined to in-memory
test databases and do not represent real approvals.

## Verification

Six focused Stage F tests passed, covering preview modes, profile validation,
authentication, deterministic independent synthetic catalogues and duplicate
benchmark IDs. Browser inspection covered desktop 1440×900, tablet 768×1024
and mobile 390×844, long text, the generic label and the sign-in error.
The production frontend build and typecheck passed. Actual selected font
rendering and authenticated populated-catalogue visuals remain unverified.
