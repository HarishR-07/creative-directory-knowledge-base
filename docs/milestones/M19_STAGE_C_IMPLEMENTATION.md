# M19 Stage C — layout and composition

## Objective and decisions

Add typed layout families, composition principles, spacing scales and content
hierarchies. Layouts reference approved supporting records and specify slots,
grid spans, navigation, image placement and ordered breakpoint transformations.
Logical reading order and all slots are preserved across breakpoints.
Declared capabilities are checked for grids, responsive layout and collapsible
navigation before selection. Actual content fit remains a human review.

## Files and interfaces

* `visual_intelligence/layout.py` registers four schemas and provides
  breakpoint selection and a layout result.
* `contracts.py`, `service.py` extend capability checks.
* `visual_api.py` exposes authenticated `POST /api/v1/visual/layout/system`.
* `tests/visual_fixtures.py` and `test_visual_layout.py` cover isolated
  examples and dependency archival protection.

## Verification

Five focused tests and the full backend suite of 214 tests passed.
An initial test fixture shared a mutable reading-order list between
breakpoints; independent lists fixed the test setup. The rerun passed.
No production records or migrations were changed. The stage commit is
recorded in the final verification report.
