# Knowledge Quality and Evidence Intelligence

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

As a separate, explicitly non-database snapshot, the committed seed fixtures currently contain 34 source catalogue rows, 10 knowledge starters, 10 industry profiles, 61 design-intelligence starters and 22 technology entries. The fixture files omit status in some places; the existing loader assigns the starters to pending review/research states and never auto-approves them. Seed metadata inspection found 29 of 34 source rows missing each of licence, repository revision and verification date; all 10 knowledge starters have no `source_url` field (and the current loader does not attach a `source_id` to them); 51 of 61 design-intelligence starters have no `source_url`; and all 10 industry starter profiles load with empty profile data. All 10 knowledge-starter summaries are at least 80 characters. These counts describe repository fixtures, not database contents or source truth.

The loader assigns the 10 knowledge starters and 61 design-intelligence rows to `pending_review`, the 10 industry profiles to `pending_research`, and the technology fixtures to 20 `pending_research` plus 2 `pending_review`. Source catalogue records are references and do not have a review-status field. No seed status is treated as approved by this audit.

## Review triage

`review.prioritized_records` contains knowledge items with non-approved status or identified metadata/content concerns. `review.prioritized_catalogue_records` does the same for technology, industry profile, design-intelligence, palette and design-example records. Each entry carries its ID/title/category, status, available source details, specific concerns and priority reasons. The `automated_correctness_score` is always `null`.

High priority indicates an approved item that lacks traceable source attribution or usable summary, or a pending item with multiple material gaps. Medium indicates a pending record or at least one notable quality concern. Low is used for remaining non-approved items without material gaps. This is an ordering aid only; the existing human review workflow remains authoritative. Records are never auto-approved, rejected or archived.

Catalogue model limitations are surfaced: some entity types do not have a direct `source_id` field (including industry profiles and palettes), so provenance cannot be consistently linked at record level without a future schema decision. No migration was introduced for this milestone.

## Source and evidence distinctions

The audit reports separately:

- Source metadata completeness: URL, licence, repository revision and last verification date. Audit output sanitizes source URLs to scheme/hostname and omits source display names, preventing embedded URL credentials and potentially private labels from appearing in reports.
- Knowledge review status: approval workflow state.
- Retrieval relevance: deterministic decision/category/topic/context matching.
- Source authority and factual accuracy: **not automatically assessed**.

An approved item or complete source record is not automatically authoritative, current, or a factual proof. Items without complete source metadata can still be surfaced as general design knowledge if the approved content passes the relevance gate; the response includes limitations. No external source is fetched.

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
