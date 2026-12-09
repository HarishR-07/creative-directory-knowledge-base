# Knowledge Quality and Evidence Intelligence

## Milestone 7 — typed evidence and researched pilot

Migration `0008_knowledge_evidence_classification` adds nullable `evidence_classification` and `source_locator` fields to `knowledge_items`. Null is retained for legacy data rather than guessed. The seven accepted classes are `standard_or_regulation`, `technical_fact`, `research_finding`, `design_pattern`, `case_observation`, `expert_recommendation`, and `hypothesis`. Administrative create/update and manual ingestion accept these optional fields; classifications are enum-validated. Human approval requires a classification and, except for a hypothesis, a registered source URL. Creative evidence retrieval further requires approved status, a non-hypothesis classification and a source URL. Hypotheses may be reviewed as hypotheses but never presented as factual support. Existing approved legacy records without classification are excluded from the Creative Engine until a reviewer classifies and re-approves them.

Source author/publisher, publication date, access date, revision/version and licence are retained only when known. Unknown metadata stays unset. `source_locator` points to a source section or criterion; it does not create claim-level citations. The current one-source-per-item relationship cannot record multiple independent sources for one claim.

The seed fixtures add eight evidence records: 6 `research_finding`, 1 `expert_recommendation`, and 1 `standard_or_regulation`; all eight remain `pending_review`. Three structured B2B technology, consumer ecommerce, and healthcare patient-portal profiles also remain `pending_review`. The idempotent loader links profile patterns to item IDs and adds industry/audience/business-model facets. It does not auto-approve. The healthcare profile is limited to patient-portal UX; the available AHRQ report does not support generalized clinic-marketing or appointment-flow conclusions. The pilot lacks inspected sources sufficient for conclusions about product pricing, security, integrations, returns, clinician credentials, appointment availability, privacy policies or clinical claims.

Only a human-approved profile pattern can change a generated decision. At runtime, the engine matches its industry category and optional model/audience tags, confirms every referenced item is still approved, classified and source-backed, then applies the existing category/topic/facet relevance gate. Its recommendation and item IDs appear on the decision; evidence class, locator, URL and limitations remain with the linked evidence. Without a matching pattern the provisional heuristic is used and the decision is labeled `system_interpretation`.

### Human review rubric

Reviewers should record a disposition and rationale for each dimension; automated checks do not decide approval.

| Dimension | Reviewer check |
|---|---|
| Source credibility | Is the publisher/author identifiable and suitable for this claim? |
| Evidence accuracy | Does the linked section substantively support the concise summary? |
| Industry relevance | Does the source population/product/service match this profile's scope? |
| Audience relevance | Are the roles/tasks evidenced rather than inferred from stereotypes? |
| Scope and limitations | Are geography, date, sample, device, study type and exceptions represented accurately? |
| Website decision usefulness | Does this support a real page/navigation/interaction choice, and is uncertain use reversible? |

Approval requires a human to verify the record and its profile links. Source accessibility, a classification label, or passing tests is not a factual-correctness verdict.

### Sources inspected for the pilot

- [Nielsen Norman Group, “B2B vs. B2C Websites: Key UX Differences”](https://www.nngroup.com/articles/b2b-vs-b2c/) — Page Laubheimer, 2016-05-29. Used for buying-group roles and technical compatibility content; age is a material limitation.
- [Baymard, “Product Listing UX: What Information to Display in Product Listings”](https://baymard.com/research-articles/product-listing-information) — Iva Olah, 2023-05-30. Used for catalog-dependent product attributes and comparison context.
- [Baymard, “Product List UX 2025”](https://baymard.com/research-articles/current-state-product-list-and-filtering) — Mark Crowley, published 2024-08-22 and updated 2025-09-09. Used narrowly for discovery/filtering scope, not as a universal filter prescription.
- [Baymard, Cart and Checkout UX Research](https://baymard.com/research/checkout-usability) — overview page inspected 2026-12-09. The page does not state a publication date or individual author; underlying premium guidelines were not inspected.
- [AHRQ, “Designing for Demographics: Optimizing the Usability of Patient Portals — Final Report”](https://digital.ahrq.gov/sites/default/files/docs/citation/r03hs026289-ahmed-final-report-2022.pdf) — 2022. Used only for patient-portal population/access needs; samples are not nationally representative and this does not directly evidence clinic marketing or appointment websites.
- [W3C, Web Content Accessibility Guidelines 2.2](https://www.w3.org/TR/WCAG22/) — current version is dated 2024-12-12. Used as a technical standard; it does not establish jurisdiction-specific legal obligations or prove site conformance.

The seed catalogue records 2026-12-09 as the access/verification date for these inspected pages. No licence or usage permission was inferred; those fields remain unset. The seeded summaries are original concise paraphrases, not copied source text.

## Current implementation

The knowledge audit is read-only and runs against the configured application database. From `backend/`:

```powershell
python scripts\audit_knowledge.py --format markdown
python scripts\audit_knowledge.py --format json
```

It reports modeled entity counts; knowledge review status, category, industry-facet and source counts; missing source links and source metadata; stale source verification dates; duplicate/conflict candidates; critical issues, recommended improvements and informational observations; review-priority reasons; topic and industry coverage; and retrieval readiness. It also reports review status by catalogue entity and creates a separate human-review queue for catalogue records.

The service in `backend/app/creative_engine/knowledge_quality.py` only issues reads. It does not alter approval state, write reports, or infer authority. Priority labels reflect workflow state and metadata gaps. No correctness score is produced. A 730-day source age is flagged for review, not declared invalid. A short summary is a retrieval-quality concern, not proof that its content is wrong. Exact normalized summary/title matches are candidates for human inspection.

### Local database inspection result

At this checkout, `backend/creative_directory.db` exists but contains only an empty `alembic_version` table; it has no application tables. The audit CLI therefore reports `database.status = unavailable` and deliberately produces no inventory counts. This does not mean that the knowledge base contains zero records. Seed JSON files are fixtures and are not represented as live database inventory. Run migrations and seed through the established local workflow if a live local inventory is needed; this audit does not initialize or mutate the database.

The pre-Milestone-7 fixture snapshot contained 34 source rows, 10 knowledge starters, 10 industry profiles, 61 design-intelligence starters and 22 technology entries. Milestone 7 adds six source references, eight evidence-backed knowledge drafts and one structured ecommerce profile; the technology/SaaS and healthcare placeholders become structured profiles. Current fixture totals are 40 sources, 18 knowledge records, 11 industry profiles, 61 design-intelligence records and 22 technologies. These are fixture counts only, not live database inventory or verified source quality.

The loader assigns all 18 knowledge records and 61 design-intelligence rows to `pending_review`; the three researched profiles are `pending_review` and the remaining eight profiles are `pending_research`. Technology fixtures remain 20 `pending_research` plus 2 `pending_review`. Source catalogue records are references and do not have a review-status field. No seed status is treated as approved by this audit.

## Review triage

`review.prioritized_records` contains knowledge items with non-approved status or identified metadata/content concerns. `review.prioritized_catalogue_records` does the same for technology, industry profile, design-intelligence, palette and design-example records. Each entry carries its ID/title/category, status, available source details, specific concerns and priority reasons. The `automated_correctness_score` is always `null`.

High priority indicates an approved item that lacks traceable source attribution or usable summary, or a pending item with multiple material gaps. Medium indicates a pending record or at least one notable quality concern. Low is used for remaining non-approved items without material gaps. This is an ordering aid only; the existing human review workflow remains authoritative. Records are never auto-approved, rejected or archived.

Catalogue model limitations are surfaced: some entity types do not have a direct `source_id` field (including industry profiles and palettes). Milestone 7 uses the existing profile JSON to reference supporting knowledge item IDs; knowledge items retain one direct source each. Multiple independent sources and sentence-level citations remain unrepresented.

## Source and evidence distinctions

The audit reports separately:

- Source metadata completeness: URL, licence, repository revision and last verification date. Audit output sanitizes source URLs to scheme/hostname and omits source display names, preventing embedded URL credentials and potentially private labels from appearing in reports.
- Knowledge review status: approval workflow state.
- Retrieval relevance: deterministic decision/category/topic/context matching.
- Source authority and factual accuracy: **not automatically assessed**.

An approved item or complete source record is not automatically authoritative, current, or factual proof. Creative evidence retrieval requires a source URL and a non-hypothesis classification, but other metadata gaps are carried as limitations. No external source is fetched at runtime.

## Decision-specific relevance gate

`backend/app/creative_engine/evidence.py` assesses evidence per creative decision. It first excludes every status except `approved`, then checks decision/knowledge category compatibility, minimum topic overlap, and contradictions in available industry/audience/business-model facets. A missing facet is treated as missing context; a known mismatching facet rejects the candidate. At least two meaningful topic tokens must overlap (or one when a decision topic contains only one token). Accepted evidence is ranked deterministically by category fit, topic overlap, matching context facets, then retrieval rank and stable ID; at most two items attach to a decision.

Relationships distinguish direct design guidance (industry facet match), contextual support (other relevant context facet), and general design knowledge (no matching context facet available). Every evidence result preserves its knowledge ID, source fields, retrieval mode, rank signal, retrieval intent, decision relevance reason and limitations. Rejected candidates are omitted rather than cited as weak support. Rank scores are never interpreted as confidence or probability.

This remains lexical and rule-based. Facet values must be curated; topical token overlap is not semantic entailment. Common/multilingual terminology may not match. Broad categories without facets remain general knowledge, and no source authority ranking is implemented.

## Coverage and retrieval evaluation

The audit reports coverage for fourteen design topics. For each it distinguishes no knowledge, unreviewed-only knowledge, or at least one approved record, plus approved record/source counts. Industry coverage is based on explicit `industry` facets and known industry profiles. “Adequate” is a provisional heuristic of at least three approved items from two source IDs; lower counts are sparse. No coverage target creates or approves content.

`evaluate_retrieval_cases()` in `backend/app/creative_engine/evaluation.py` tests ten fictional contexts with synthetic evidence, including high lexical overlap but wrong industry/category and all non-approved states. Its output is deterministic. The unit suite also tests audit counts, read-only behavior, sparse/empty databases, source gaps, and evidence relevance. These checks do not assess factual correctness, creative quality, or accessibility conformance.

## Human curation workflow

Continue using the existing Draft → Pending Review → Approved/Rejected → Archived workflow and its audit/review history. Before approval, a reviewer should check:

1. Whether the content is accurate and supported by the cited source.
2. Source identity, authority, publication/revision date, licence and attribution terms.
3. Whether the content is a standard, research finding, observation, opinion or hypothesis.
4. Industry, audience and use-case boundaries, including where advice should not be generalized.
5. Limitations, conflicts with other reviewed guidance, and whether the summary preserves the source's meaning.
6. Whether a record is genuinely useful for a specific design decision.

The audit and retrieval gate prioritize traceability and honest uncertainty; they do not replace this review.
