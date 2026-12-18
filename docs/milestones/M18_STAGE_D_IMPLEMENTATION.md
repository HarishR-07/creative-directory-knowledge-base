# M18 Stage D implementation

## System contract

`systems.build_typography_system` consumes the Stage A request and Stage C
options. It selects an eligible Stage C pair, or a common eligible family for
both roles when no pair is available. It rechecks selected files through
Stage B and rejects changed fingerprints. `typography_system_decision.v1`
uses Stage A decision statuses. Successful results contain
`typography_system.v1`, a deterministic content identity, role tokens,
file references, independent licensing checks, evidence, alternatives and
limitations. These are generated decisions and never catalogue approvals.

## Scale and roles

Default roles cover display, H1–H6, large/regular/small body, navigation,
buttons, labels, captions, overlines, numbers and supporting text. Custom role
keys are version-compatible additions. Each role has its own bounds, scale
step, line height, tracking, optional measure, usage and optional weight/style.
The chosen file must support every requested weight and style.

The default ratio is 1.25, with base sizes 16, 17 and 18px at 360, 768 and
1200px. These are starting points for readable text and gradual hierarchy
changes, not universal device breakpoints. Configure widths, base sizes, ratio,
role bounds and per-width adjustments. Sizes are clamped to role bounds.
Linear interpolation clamps outside the endpoints. Fixed mode uses steps.
Heading ordering and a 16px body minimum are enforced at each breakpoint.
High reading intensity adds body leading and high density caps body measure
at 65 characters. Unspecified context remains unknown.

## Scripts, accessibility and explanations

Script overrides identify a role, approved family, specific asset and required
coverage. Each is checked for capabilities and licensing. Generic fallbacks
are explicitly configured and unverified. No fonts are loaded. The system
reports size, hierarchy, line-height and measure checks, optional supplied
text/background contrast, and unknown zoom behavior. Browser reflow, actual
rendering, other color states and full accessibility conformance require review.

Explanations distinguish recorded evidence, design heuristics and unknowns.
Unknown licensing or unsupported coverage prevents a system from being
recommended. Free-text accessibility requirements remain unresolved until
separately evaluated.

## Verification

Eight focused Stage D tests passed, covering deterministic generation,
responsive bounds, custom breakpoints, scripts, fallbacks, accessibility,
empty knowledge and read-only behavior. Synthetic approvals exist only in
isolated test databases. No migration or production record changes are needed.
