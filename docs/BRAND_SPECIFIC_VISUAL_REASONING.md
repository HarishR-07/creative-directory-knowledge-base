# Brand-Specific Visual Reasoning

## Pre-implementation audit

### Baseline

Milestone 12's committed report is `end_to_end_quality_report.json`, generated from the unchanged eight-case `real_brand_cases.json`. Its input SHA-256 is `e75743136f7fd311d794046bea2c42a2287c0b5f2c56a583023aa2e2d4df413e`. The report passes 8/8 cases and 136/136 named structural checks. This verifies output structure and reference integrity, not visual quality.

The eight generated design systems contain exactly one distinct color-token signature and one distinct typography-family signature. All eight use `#FFFFFF`, `#F4F5F6`, `#202124`, `#D1D5DB`, `#315B68` and `system-ui` for display, body and interface text. Six of 28 company pairs share a homepage section hierarchy. The Linear/Jira and Duolingo/Coursera pairs have different page architectures, but share palette and typography. The baseline uses a fresh empty knowledge database and therefore retrieves no approved evidence.

### Findings from the implementation

The brand briefs contain materially different positioning, audience, offers and actions, but none supplies `existing_visual_identity` or `brand_personality`. Therefore the inputs do not justify inventing eight distinct brand palettes or claiming established brand identities. A shared accessible foundation is reasonable.

The repeated outputs also have implementation causes:

1. `build_design_system` hard-codes the page, surface, body-text and border colors. When no source identity color exists, it uses a fixed provisional accent. `_accent_from_direction` looks only at direction copy; when no listed hue cue appears, it returns `#315B68`.
2. Display, body and interface typography roles are all fixed to `system-ui`, regardless of explicit personality, positioning, or reading context. The typography rationale merely echoes broad direction copy.
3. The spacing scale and reading/workspace widths are constant. Only a single density label changes with a coarse product-complexity signal.
4. Some component choices already use strategy: primary action, role routes, proof needs and comparison patterns. This is why strategic/page architecture can differ while visual tokens remain identical.
5. The design-system schema carries rationale, origin, confidence, source attributes, evidence IDs and assumptions, but does not yet capture decision-specific constraints or alternatives. System-generated typography and component decisions are labeled `medium` confidence despite being heuristic.
6. The selected directions themselves often contain generic color language such as “Use supplied identity colors”; that is not a brand-specific color signal and does not answer what to do when the brief supplies no colors.

### Evidence and database state

The Milestone 13 fixture report describes 41 seeded records: 31 source-linked and 10 unlinked research placeholders, all configured as pending review, with zero fixture approvals. Its checks do not establish the live database state. The read-only local knowledge audit reports the configured application database as unavailable because required tables could not be queried, so no live approval counts can be asserted. The engine's existing retrieval path requires approved status, a non-hypothesis classification, an HTTP(S) source URL and an item-level locator; the review endpoint requires a source locator and human confirmations before approval. This milestone must use that path and treat empty retrieval as no approved knowledge available.

## Implementation

`backend/app/creative_engine/design_system.py` now separates supplied identity, low-confidence deterministic interpretation and provisional shared defaults. It reads only explicit style cues from personality, preferences and positioning; industry and company name are not palette selectors. It preserves a supplied color exactly, checks its contrast against the proposed white canvas and warns when it is unsuitable for text on white. With no matching visual cue it retains a neutral provisional accent and surfaces the missing visual direction as an unknown.

Typography can respond to explicit editorial/crafted traits for the display role and to clearly reading-heavy content for text spacing. Otherwise it uses available system stacks and labels the choice provisional. No external fonts or dependencies are introduced. Strategy signals continue to shape density, content paths, conversion flow, comparisons, proof and forms. Those recommendations remain low-confidence hypotheses and retain source attributes, constraints, alternatives and assumptions. Pending or insufficient evidence is excluded.

`backend/app/creative_engine/schemas.py` exposes visual unknowns and decision constraints/alternatives. New focused tests cover explicit cues, preserved low-contrast identity colors, sparse briefs, strategy-shaped components and pending-evidence exclusion. Existing direction-selection and blueprint flow are unchanged.

## Benchmark methodology and limitations

Run `backend/scripts/run_brand_visual_reasoning_benchmark.py` from the repository root or backend environment. It verifies the input digest against the committed Milestone 12 report, evaluates the same eight briefs in a fresh disposable SQLite database, and writes `data/benchmarks/brand_visual_reasoning_report.json`. It does not rewrite the M12 source inputs, generated snapshots, or report. The report includes each current input, strategy, selected direction, blueprint and design system, structural checks, exact-signature counts, pairwise Jaccard similarities, architecture matches against baseline, evidence state and explicit human-review status.

The similarity metrics are descriptive output comparisons, not quality scores. They do not penalize shared choices, and cannot establish visual appropriateness. The generated 8-case report passed all 8 structural evaluations and preserved all 8 page architectures. It reports one palette and one typography signature in both baseline and current output: all benchmark briefs omit brand colors and personality. It reports lower mean layout similarity (0.8572 to 0.6786) while the component and page similarities remain close (0.2273 to 0.2156 and 0.5357 to 0.5357). This supports a claim of more strategy-sensitive layout tokens, not distinct brand identities. The traceability counters are populated for 48/48 decisions each for constraints, alternatives and source/assumption context. The fresh database has no approved evidence; production knowledge quality therefore remains unmeasured.

The report also records the requested contrastive pairs. Linear/Jira differ on five inferred strategy signals and on their middle-page architecture; Duolingo/Coursera differ on six strategy signals and their middle-page architecture. Both pairs still have identical palette and typography signatures. Their differences are grounded in brief content and remain low-confidence where inferred; they are not evidence of human-validated visual differentiation.

Human evaluation is still pending. No reviewer IDs, ratings or explanations are included or inferred. The M9B human-review packet and sealed answer key remain separate from this benchmark report. Independent reviewers should assess appropriateness and strategic differentiation before engine changes proceed further.

## Remaining risks and future work

1. **Highest impact — obtain independent human ratings.** Review whether the evidence-sensitive recommendations fit each company and whether the Linear/Jira and Duolingo/Coursera strategies differ meaningfully beyond copy. Record actual scores, rationale and disagreements in the existing evaluation materials.
2. **High impact — gather verified visual inputs.** The current eight briefs lack color identity and visual personality. Ask owners for approved identity assets, color roles, typography constraints, language/script and accessibility requirements. Keep defaults provisional until then.
3. **High impact — improve deterministic reasoning with reviewable evidence.** Expand tests for explicit brand traits, content density, audience routes and business model. Map an approved knowledge item to a decision only when its source, locator, review status and scope directly support that decision. The unavailable local knowledge database prevents production approval-state auditing here.
4. **Medium impact — validate rendered results.** Check real foreground/background pairs, responsive reflow, system-font rendering, keyboard behavior and reduced-motion handling in browsers with representative content. The present report is structural and cannot substitute for this.
5. **Later — consider an LLM only for residual interpretation gaps.** Only consider it after human-reviewed examples and deterministic/evidence-based improvements show where ambiguity remains. This milestone adds no LLM or paid API.

The principal remaining limitation is that deterministic rules cannot infer a real brand's visual identity from sparse strategic positioning. Inventing arbitrary differences would make outputs look diverse without making them better supported. No Milestone 15 or 16 work is included.
