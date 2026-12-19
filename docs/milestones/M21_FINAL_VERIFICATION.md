# M21 final verification

## Acceptance status

**Partially complete.** The technical checks below passed in the described environments. Approved evidence coverage and independent designer validation remain unproven. Human review remains authoritative. No proposal was approved or imported into the user's database for this verification.

## Phase Zero and implementation

The [Phase Zero audit](M21_PHASE_ZERO_INTELLIGENCE_AUDIT.md) found absent approved coverage, generic legacy guidance, weak evidence signalling and disconnected previews. M21 improved deterministic retrieval eligibility and ordering, protected spatial fallbacks, prepared source-linked proposals, differentiated three provisional plans, added blueprint quality status and extended the Linux browser workflow to the M21 branch. The full customer workflow remains deferred.

The selector retains review-state, source, rights and capability gates. Legacy design-system proposals do not inherit generic category evidence. Blueprint quality distinguishes contextual inference from direct topical support. A subsequent correction aligned colour, layout, component and asset explanations with their actual contextual basis. Regression tests cover the correction.

## Knowledge inventory and governance

The disposable starter seed contained 48 sources, 41 pending knowledge items and 61 pending design records. The checked-in catalogue contains 30 structured typography proposals. M21 prepared 18 priority-sector planning proposals, nine typed experience proposals and six secondary-sector research proposals on disk. These 33 proposals remain unsubmitted. Their existence does not increase approved coverage.

| Proposal readiness | Count |
|---|---:|
| Ready for human review | 3 |
| Requires additional evidence | 12 |
| Duplicate or overlapping | 9 |
| Insufficiently supported | 3 |
| Licensing or provenance uncertainty | 6 |

The [readiness review](M21_RESEARCH_PROPOSAL_REVIEW_READINESS.md) records each proposal, its source, limitations, classification and reason. It gives a prioritized human review order and the existing submission and review steps. Confidence is low and rights are unknown pending review.

## Retrieval and recommendation quality

Nine briefs were evaluated against a freshly seeded in-memory SQLite catalogue. The run selected zero directly supported blueprint decisions and zero approved spatial records. All nine integrated requests lacked supported visual capability declarations. No source was treated as proof of a specific brand recommendation. Generic guidance and provisional suggestions remain labelled accordingly.

Architecture proposes a project index and plan/detail sequence, Source Serif 4 display and an earth accent. SaaS proposes a workflow-led sequence, Source Sans 3 and a blue-green accent. Hospitality proposes property and room comparison, booking entry, Source Serif 4 display and a green accent. These are contextual hypotheses. Fonts, imagery, brand identity and implementation constraints require review. Motion and accessibility guidance remain largely generic, with a 2D spatial fallback. See the [quality review](M21_ACCEPTANCE_QUALITY_REVIEW.md) for domain comparisons and the verified explanation correction.

## Benchmark methodology and comparison

The real direction, blueprint and integrated recommendation services were run with the first returned direction explicitly selected. The original three practical-test request brands were retained, with six additional hypothetical briefs. Two consecutive runs matched the stored outputs. Original scores and historical results were preserved. The M21 ratings are preliminary unblinded assistant judgments on a 1–10 scale. Different evaluators scored the baseline and M21, so changes do not establish measured gains.

| Dimension | Baseline A / B / C | M21 A / B / C |
|---|---|---|
| Business understanding | 6 / 6 / 6 | 7 / 7 / 7 |
| Audience relevance | 5 / 5 / 5 | 6 / 6 / 6 |
| Originality | 4 / 4 / 4 | 5 / 5 / 5 |
| Typography | 3 / 3 / 3 | 5 / 4 / 5 |
| Visual coherence | 5 / 4 / 4 | 6 / 6 / 6 |
| Motion suitability | 4 / 4 / 4 | 5 / 5 / 5 |
| Interaction quality | 5 / 5 / 4 | 6 / 6 / 6 |
| 3D suitability | 4 / 4 / 4 | 4 / 4 / 4 |
| Accessibility | 5 / 5 / 5 | 5 / 5 / 5 |
| Technical feasibility | 5 / 5 / 5 | 5 / 5 / 5 |
| Explainability | 3 / 3 / 3 | 4 / 4 / 4 |
| Practical usefulness | 5 / 5 / 4 | 6 / 6 / 6 |

The [benchmark evaluation](M21_BENCHMARK_EVALUATION.md) includes all nine briefs and limitations.

## Technical verification

| Check | Result |
|---|---|
| Backend suite | 266/266 passed after the explanation correction |
| Benchmark reproduction | 9/9 outputs matched the stored results |
| Frontend dependencies | Next.js 16.5.3, Node.js 24.18.1, npm 11.16.0 |
| Clean frontend installation | `npm ci` passed in isolated Linux |
| Frontend typecheck | Passed |
| Production build | `npm run build` passed in Ubuntu WSL with Next.js 16.5.3 |
| npm audit | 0 vulnerabilities |
| Python audit | Original pip 25.0.1 tooling reported 12 advisory entries; pip 26.3.1 removed those findings. `pip check` passed and pip-audit reported zero known vulnerabilities in the verified environments |
| SQLite | Disposable migrated and seeded database returned `integrity_check` ok and no foreign-key violations. Existing test database hashes remained unchanged |
| Browser | 8/8 Playwright tests passed against the real production frontend and backend, using disposable data |

Windows Application Control blocked native SWC and the Windows fallback could not spawn npm. The supported Linux build succeeded using the committed lockfile. Missing lockfile resolution and integrity metadata was restored from the official npm registry without changing package versions. The Linux Playwright browser download was blocked by network access, so the installed Windows Chrome ran the locked Playwright suite against WSL services with video disabled. The older Edge/CDP smoke harness hung and was stopped. Its cross-origin login checks were independently confirmed to return 403. The successful Playwright run covers the integrated M18/M19/M20 previews, authentication and review actions, and M21 unapproved-knowledge labels. A missing favicon produced a console 404 in the first run; it was fixed and the suite passed on retest.

Responsive checks passed at 1440×900, 1280×800, 768×1024, 390×844 and 360×800. The browser suite checks page overflow and preview content. The M21 evidence-status test also passed at desktop and mobile widths. This was local verification, with no new GitHub Actions run claimed.

## Security and isolation

Review and authentication regression tests passed in the backend suite. Browser tests used synthetic credentials and records in a separate database. Admin and review routes retain their authentication dependencies. The CI workflow uses generated credentials, masks sensitive values and has read-only repository permissions. The workflow now pins the audited pip and pip-audit tooling. No user database, production secret or original OneDrive checkout was modified for testing.

## Independent validation

The [designer validation package](../product-validation/M21_INDEPENDENT_DESIGNER_VALIDATION.md) contains the original briefs, blinded evaluation instructions and a reusable scoring sheet. Independent participants and independently reviewed briefs both remain at zero. Automated diagnostics and internal scores cannot establish designer acceptance.

## Git and remaining acceptance

Work remains on `codex/m21-creative-intelligence-quality`, following implementation commit `d62aea30e966a46cb4b228b9236c64214a91baff`. Verification repairs, proposal triage, recommendation corrections and the designer package have separate commits. The final report is committed separately. Pre-existing untracked practical-test material was preserved.

The implementation history includes `a9eefc6` for Phase Zero, `3dd64d3` for retrieval, `b2ab981` and `40cd4ac` for proposals, `65b76f5` for recommendations, `25cd1f2` and `0c593dc` for benchmarking, `316ac9d` for integration, `4c5b57a` for additional research, and `314f41f` and `a16afdd` for examples and score labels. Subsequent commits are `5ff8678` for verification repairs, `84d8883` for proposal readiness, `03e3bac` for the explanation correction and `7b3c760` for the designer package.

Push is withheld because approved evidence coverage and independent quality acceptance remain unproven. No merge, force-push or deployment occurred. Human reviewers must verify sources, rights and suitability before approving records through the existing workflow. Then rerun the same briefs with approved knowledge, inspect actual assets and rendered accessibility, and collect independent designer assessments. Review source-specific entailment, language coverage, performance and production integration before declaring acceptance. M22 and later customer workflows remain outside this milestone.

See [retrieval](M21_KNOWLEDGE_RETRIEVAL.md), [governance](M21_EVIDENCE_GOVERNANCE.md), [recommendations](M21_RECOMMENDATION_INTELLIGENCE.md) and [limitations](M21_KNOWN_LIMITATIONS.md).
