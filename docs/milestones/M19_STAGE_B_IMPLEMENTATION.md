# M19 Stage B — colour intelligence

## Objective and design

Add typed colour theory, palettes and semantic guidance to the shared registry.
Palettes define opaque sRGB swatches, role mappings, light/dark themes,
interaction states and explicit contrast pairs. Semantic guidance references
an approved palette. The shared service filters context, permissions and
capabilities before deterministic ordering.

The colour system checks declared normal text pairs at 4.5:1 and large text,
control and focus pairs at 3:1. Disabled-state checks are flagged for review.
Hue relationships use simple documented angular heuristics when chromatic
swatches support them. Failed active contrast or known relationship checks
prevent selection. Missing or non-computable relationships remain unknown.
This does not certify accessibility of a rendered interface.

## Files and interfaces

* `visual_intelligence/colour.py` adds schemas, HSL conversion, relationship
  and contrast checks, and the colour result service.
* `contracts.py`, `service.py` and package registration add eligibility hooks
  and contextual mismatch filtering.
* `visual_api.py` exposes authenticated `POST /api/v1/visual/colour/system`.
* `tests/visual_fixtures.py` and `test_visual_colour.py` add isolated fixtures
  and tests. Existing colour contrast and catalogue endpoints remain intact.

## Verification

Six focused tests and the full backend suite of 209 tests passed. Tests cover
known contrast, theme references, failures, deterministic selection,
semantic references and empty knowledge. Database SHA-256 remains unchanged.
No production records or migrations were added. Theme rendering and
contextual associations require human review.

The exact commit hash is recorded in the final verification report.
