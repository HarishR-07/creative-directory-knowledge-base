# Design System Intelligence Layer

Milestone 11 adds a deterministic `design_system.v1` object inside the existing `website_blueprint.v1`. The current endpoint and response envelope remain in place; the new object is additive. Strict response consumers should accept the additional `blueprint.design_system` field.

## Inputs and provenance

The layer consumes the normalized brand brief, M10 `WebsiteStrategy`, the selected creative direction, applicable constraints, and the approved evidence already included in the blueprint request result. It serializes the eight typed strategy signals and preserves unresolved strategy fields in `strategy_unknowns`. It does not fetch URLs, call an LLM or paid service, write catalogue records, or use pending palette/example entries as evidence.

Every decision identifies its origin, confidence, brief attributes, evidence IDs, rationale, and assumptions. Direct user colors remain user-provided and their semantic role is still subject to confirmation. Accent proposals without supplied brand colors use bounded deterministic cues from the selected direction's color language; these remain low-confidence proposals. If no cue matches, the output explains the neutral fallback. This is a heuristic proposal, not a claim about brand identity or color psychology.

## Output areas

- Semantic color tokens, HEX validation, and pairwise contrast measurements against the proposed page background.
- Responsive display, body, and interface typography roles with fallback stacks and licensing/availability caveats.
- A spacing and content-width scale whose density follows the strategy's product-complexity signal.
- Audience-route, proof, comparison, action, and form patterns selected from strategy signals.
- Keyboard, focus, state feedback, reduced-motion, and user-supplied motion restriction guidance.
- Visual asset guidance that excludes fabricated proof, unverified product screens, and unsupported claims.
- Area-level decisions with provenance and a validation summary.

## Limits

Contrast values test only a foreground/background pair. They are not a full WCAG conformance result and do not validate all component states, sizes, or rendered surfaces. System fonts and spacing values are implementation starting points, not user-tested results. Accent cue mapping is intentionally conservative and requires human brand review. Existing approved knowledge is attached only when it is in the existing evidence pack and passes the existing review/relevance gates. No design catalog migration or new dependency is introduced.

The layer is covered by blueprint API regression checks for schema versioning, user-color provenance, strategy-driven pattern differences, motion restrictions, contrast data, and evidence boundaries. Full suite status is reported from Ubuntu CI; Windows local execution has previously stalled before application tests.
