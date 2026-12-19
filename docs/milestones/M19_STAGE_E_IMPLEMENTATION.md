# M19 Stage E — components and interface patterns

## Objective and architecture

Represent semantic component types, visual treatments, content slots and
interaction state transitions separately. Components reference approved
interaction patterns and can constrain compatible layout families. Selection
filters by requested type and layout. Interactive components require keyboard
and focus guidance, and modal/overlay patterns require focus management.
Colour, typography and spacing names reference design tokens without copying
their definitions. Actual behavior requires implementation and review.

## Files and interfaces

* `visual_intelligence/components.py` adds component and interaction schemas
  and selection.
* `catalogue.py` resolves cross-domain dependencies within the approved
  snapshot before filtering the requested domain.
* `contracts.py` and `service.py` support typed link validation and
  candidate predicates.
* `visual_api.py` exposes authenticated `POST /api/v1/visual/components/select`.
* `tests/test_visual_components.py` covers states, focus, layout compatibility,
  selection and deterministic output.

## Verification

Four focused tests and the full backend suite of 224 tests passed. The
initial focused test exposed a cross-domain snapshot bug: dependency records
were omitted when querying one domain. The snapshot now validates all
approved visual dependencies before returning the requested domain.
No production records or migrations were added. The final report records
the exact stage commit.
