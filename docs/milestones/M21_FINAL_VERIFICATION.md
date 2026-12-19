# M21 final verification

## Status

**Partially complete.** Retrieval, reviewable proposals, contextual legacy plans and the nine-brief runner are implemented. Approved-corpus quality gains and frontend production verification remain unproven. No push was performed.

## Findings and implementation

Phase Zero identified absent approved coverage, generic legacy guidance, weak evidence signalling and disconnected previews. Stages A–E improved deterministic eligibility and ordering, protected spatial fallbacks, prepared source-linked proposals, differentiated three provisional plans, added explicit blueprint quality status, and extended the existing browser CI trigger to the M21 branch. The full customer workflow remains deferred.

The shared selector preserves review-state, source, rights and capability gates. Legacy design-system proposals do not inherit generic category evidence. The blueprint quality assessment distinguishes contextual interpretations from direct topical support and warns that source entailment requires review.

## Inventory and coverage

The disposable starter seed contained 48 sources, 41 pending knowledge items and 61 pending design records. The checked-in catalogue also contains 30 structured typography proposals. M21 adds 18 priority-sector planning proposals, nine typed experience proposals and six secondary-sector research proposals on disk. None was approved or imported into the user's database.

The nine-brief run selected zero directly supported blueprint decisions and zero approved spatial records. The integrated visual requests were capability-limited. The new proposals require human review before authoritative selection.

## Benchmark

All nine briefs ran against the real services with an isolated starter catalogue. A–C use the original request brands. The baseline scores are preserved in the runner and the [benchmark review](M21_BENCHMARK_EVALUATION.md). The review includes preliminary assistant judgments, which are not independent designer ratings. The priority plans are more specific in their proposed layout, imagery, color and type. No approved-evidence improvement was demonstrated.

## Verification

- Complete backend suite passed 266 tests. Two consecutive benchmark runs produced identical results for all nine briefs.
- Retrieval, M20 spatial, historical reproduction, creative engine, API quality status and benchmark tests passed.
- A disposable SQLite database was migrated and seeded. integrity_check returned ok and foreign_key_check returned no rows. Both existing test database hashes remained unchanged.
- Frontend typecheck and build exited 1 because tsc and next were unavailable in the incomplete local dependency directory. No frontend installation was attempted in the sandbox.
- npm audit exited 1 with ENOTFOUND for registry.npmjs.org. The earlier M20 audit result cannot establish current security status.
- Browser tests were not run. The existing Linux browser workflow now also targets the M21 branch. Its YAML, branch trigger and read-only contents permission were checked locally. No M21 CI run exists from these unpushed commits.
- WSL enumeration returned Wsl/E_ACCESSDENIED. The Computer Use skill prohibits terminal automation, so it could not be used to install or run the host frontend.
- Backend authentication and review regression tests passed as part of the suite. No new dependencies or secrets were added.

## Git and next steps

The M21 branch contains separate audit, foundation, proposal, recommendation, benchmark and integration commits. Pre-existing untracked docs/product-validation files were preserved. The commit history records the exact hashes. No merge, force push or deployment occurred.

The preceding commits are a9eefc6 (audit), 3dd64d3 (foundation), b2ab981 and 40cd4ac (priority proposals), 65b76f5 (recommendations), 25cd1f2 and 0c593dc (benchmark), 316ac9d (integration), 4c5b57a (secondary research), and 314f41f and a16afdd (output examples and labels).

Push is withheld because the requested full verification and evidence-quality acceptance have not succeeded. Restore a supported frontend runtime, run typecheck, build, audit and browser tests, and review the proposals with designers. Reassess the same briefs after approval with a consistent independent rubric.

## Remaining limitations

The new plans are provisional. Source-specific entailment, real assets, cross-language rendering, rendered accessibility, performance and production integration need review. A guided internal designer discovery session can examine the proposals. External self-service testing should wait for approved coverage, a connected workflow and successful frontend verification. M22–M24 retain the customer workflow, generation and integration work.

See [retrieval](M21_KNOWLEDGE_RETRIEVAL.md), [governance](M21_EVIDENCE_GOVERNANCE.md), [recommendations](M21_RECOMMENDATION_INTELLIGENCE.md) and [limitations](M21_KNOWN_LIMITATIONS.md).
