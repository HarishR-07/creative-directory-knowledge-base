# Real-world brand benchmark

## Purpose and method

This benchmark checks whether the existing deterministic engine translates verified business context into differentiated website plans. It is not a design-quality certification, usability study, or production test. The benchmark has eight real businesses across four adjacent domains, including two contrastive pairs: Linear/Jira (team software) and Duolingo/Coursera (education technology). Cases are represented using short factual summaries rather than copied page text.

The case register is `data/benchmarks/real_brand_cases.json`. It distinguishes company-described facts from claims not verified for this exercise and points to primary public sources. URLs are research references only. No page fetching or scraping occurs, and none of these sources or claims is loaded into the approved knowledge base. Consequently, generated designs have no source-backed evidence; business details in the input are user-supplied benchmark facts, not retrieval evidence.

Run from `backend/` with the project environment:

```powershell
..\.venv\Scripts\python.exe scripts\run_real_brand_benchmark.py
```

The runner uses a fresh in-memory SQLite database and the normal profile, direction, and blueprint functions. It writes exact normalized inputs and full structured outputs to `data/benchmarks/real_brand_outputs.json`, with generation timestamp and retrieval-state note. Outputs are deterministic for the same code/database snapshot; the timestamp is not. The checked-in snapshot records the run used for this report. It does not imply real-source evidence has been approved.

## Human rubric

Two reviewers should independently score every case from 1 to 5. Cite specific output fields and brief facts for each score. Average scores only after recording disagreement; resolve differences of more than one point with a short written rationale. “Not enough information” is a valid observation and should not be rewarded as confident invention.

| Criterion | 1 — weak | 3 — adequate | 5 — strong |
|---|---|---|---|
| Brand specificity | Could fit almost any business; supplied details are absent. | Uses a few supplied details, but most direction remains category-level. | Several consequential recommendations trace clearly to this case’s positioning, products, audience, or goal. |
| Business-model understanding | Misstates or ignores how the business offers value. | Broadly recognizes the model but misses a key decision or journey. | Information architecture and actions suit the stated transaction, evaluation, or service path. |
| Audience relevance | Audience task or literacy is mismatched. | Audience is named but weakly changes content hierarchy. | Page and interaction choices address the audience’s real decision needs. |
| Direction distinctiveness | Alternatives are cosmetic renames or near duplicates. | Alternatives differ in a few meaningful choices. | Each direction presents a coherent, genuinely different strategic option and tradeoff. |
| Visual-system coherence | Visual suggestions conflict or are arbitrary. | Palette/type/layout broadly fit but lack a clear system. | Visual choices reinforce the proposed perception and work together across components. |
| Page architecture relevance | Generic or missing pages; no useful paths. | Includes a plausible core path with some generic sections. | Pages and navigation prioritize this business’s actual tasks and offerings. |
| Section usefulness | Sections are vague filler or unsupported claims. | Several sections are actionable; others need substantial interpretation. | Each section states purpose, content, behavior, accessibility, and unresolved inputs clearly. |
| Evidence grounding and factual reliability | Invents facts, evidence, or provenance. | Mostly separates proposals from facts, with some ambiguous claims. | Facts, assumptions, proposals, unknowns, and evidence are consistently distinguished; claims stay within support. |
| Implementation practicality | Recommendations are infeasible, inaccessible, or unbounded. | A feasible baseline exists but effort and constraints are underspecified. | Clear, buildable scope with responsive/accessibility/performance tradeoffs and no unnecessary complexity. |
| Motion/3D appropriateness | Adds effects without purpose or ignores a relevant constraint. | Motion restraint is reasonable but purpose/control could be clearer. | Motion/3D is justified by task and brand, with reduced-motion/accessibility behavior; restraint scores well when appropriate. |

Automated schema validation, successful generation, and field-difference checks measure structural behavior only. They do not establish visual coherence, usefulness, accessibility in practice, or audience fit. Human reviewers must inspect those qualities.

## Initial output audit and contrastive findings

This first pass is an output inspection against the rubric, not a completed independent two-reviewer scoring exercise. No numeric human scores are fabricated. Scores remain pending reviewer assessment.

| Contrast | Output distinction observed | Remaining concern |
|---|---|---|
| Linear / Jira | Both use the broad software/team context, while Linear’s supplied issue/team workflow emphasis and Jira’s wider cross-functional planning, reporting, and automation scope appear in their respective profiles and directions. | Both remain in a coarse B2B technology category; the engine does not verify which buyer priority is primary. Product/module and enterprise procurement details remain unknown. |
| Duolingo / Coursera | Duolingo’s mobile, individual learning and short lesson framing differs from Coursera’s partner catalog, credential formats, and individual/organization routes. | Both still inherit education patterns. The generated output can express generic course discovery and enrollment conventions; source-backed claims are absent by design in this run. |

Across cases, the profile correctly marks absent brand personality and visual identity as unknown rather than extracting them from external websites. Directions use explicit input fields and heuristic industry/model branches. Blueprints consistently provide useful scaffolding, accessibility/responsive notes, and cautions against inventing proof. The repeatable weakness is templated structure: hero/value proposition, offer pathways, proof/reassurance, and primary action recur, and proposed colors/type are largely generic. These outputs are a credible structured starting point, not yet a reliable distinctive creative director.

## Findings and priorities

1. **Highest: finish human scoring.** Have two reviewers score all eight outputs independently, especially within the paired cases. Record evidence for every judgment and resolve disagreement; the current report intentionally has no subjective numeric score.
2. **High: increase input sensitivity in page/section plans.** Measure whether audience, positioning, business model, and desired action change specific sections and their order, beyond title and summary text.
3. **High: improve visual specificity without inventing identity.** Keep unverified brand colors/type unknown, but make visual proposals conditional and explain which supplied positioning signal each proposal responds to.
4. **Medium: benchmark evidence use separately.** Repeat after a human curator approves appropriate source-backed knowledge. Track evidence precision/limitations separately from creative quality; this empty-knowledge run cannot evaluate retrieval grounding.
5. **Medium: bring real customer content into a later benchmark.** These are real companies but benchmark briefs are concise summaries, not owner-provided discovery interviews. Validate assumptions with business owners before treating the outputs as production recommendations.

## Limitations

- Source records are primary-source links collected for research, not independently reviewed or approved knowledge. Company self-descriptions may be promotional and change over time.
- Several statements are deliberately broad. Pricing, current feature availability, exact buyer roles, and local market differences are unknown unless a cited source establishes them.
- The run uses an empty knowledge database and cannot evaluate approved-evidence retrieval or knowledge relevance.
- Only eight cases and two contrastive pairs are included. This is a diagnostic sample, not a representative industry study.
- No user research, usability testing, visual rendering, or production accessibility audit was performed.
- The benchmark does not compare against human-created professional website briefs or measure conversion outcomes.
