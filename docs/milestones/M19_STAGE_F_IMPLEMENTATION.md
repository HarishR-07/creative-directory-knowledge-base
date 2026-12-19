# M19 Stage F — cross-domain visual intelligence

## Objective and architecture

Coordinate approved colour, layout, art-direction and component candidates
with an M18 typography system. A validated brief declares capabilities,
identity colours, restrictions, conversion and optional asset permissions.
Missing context, knowledge and capabilities produce explicit outcomes.
Free-text restrictions require review before selection.

The coordinator reuses one visual catalogue snapshot and M18's independent
eligibility and system service. It evaluates bounded combinations, checks
theme and text contrast, identity colours, art references, component layout,
colour, type and spacing compatibility, and interaction capabilities. Optional
assets require explicit rights and matching image categories. It preserves
conflicts and unknowns. Approved direction records can support matching
combinations without forcing them.

Ranking exposes context matches, coherence, evidence, feasibility,
accessibility, performance and brand dimensions. The simple capped context
count orders candidates; other checks provide one point each when supported.
Unmeasured performance remains unscored. These values are ordering heuristics,
not objective aesthetic quality. Rendered coherence requires review.

## Files and interfaces

* `visual_intelligence/direction.py` adds direction knowledge, contracts,
  consistency checks, bounded ranking and coordination.
* `contracts.py` and `service.py` add structured conversion, density and
  complexity signals and snapshot reuse.
* `visual_api.py` exposes authenticated `POST /api/v1/visual/directions`.
* `creative_engine/schemas.py`, `blueprint.py` and `main.py` add opt-in
  visual intelligence to the blueprint response, with administrator
  authorization for this opt-in. Legacy response shape remains unchanged.
  The attached direction is the precise contract; legacy blueprint proposals
  remain available and are not automatically rewritten.
* `tests/test_visual_direction.py` exercises isolated M18 and visual fixtures.

## Verification

Six focused tests and all 230 backend tests passed. Tests cover complete and
partial knowledge, conflicting palettes, alternatives, capabilities,
determinism, M18 integration and authentication. No production records,
dependencies or migrations were changed. Human review remains necessary for
visual coherence and implementation feasibility beyond declared capabilities.
The final report records the stage commit.
