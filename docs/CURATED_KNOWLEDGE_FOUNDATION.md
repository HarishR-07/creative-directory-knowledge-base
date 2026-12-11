# Curated Knowledge Foundation and Evidence Validation

## Purpose and status

Milestone 13 adds a compact source-backed design knowledge set to the existing knowledge review and retrieval system. It prepares useful material for human review; a citation or automated check does not establish that a claim is correct.

The seed fixture contains **41 knowledge records**: **31 source-linked curated records** with item-level locators and **10 unlinked research placeholders** retained from the earlier starter list. The placeholders are topics for future research, not factual evidence. The seeder assigns every record `pending_review`. The deterministic report therefore records **0 approved** and **0 rejected** in the fixture; these are not claims about a populated production database.

The generated [curated knowledge report](../data/benchmarks/curated_knowledge_report.json) records fixture counts, input hashes, source-link and locator checks, review-state expectations, and synthetic retrieval results. Reproduce it from `backend/`:

```powershell
.venv\Scripts\python.exe scripts\audit_curated_corpus.py
```

It checks title uniqueness, source-catalogue references, valid HTTP(S) URLs, item-level locators, source inspection metadata, pending seed status, and deterministic synthetic retrieval. The report currently records 41 seed rows, 31 source-linked records, 10 unlinked research placeholders, 14 referenced source pages with inspection metadata, 0 approved and 0 rejected fixture records, 4/4 source-traceability checks, and 10/10 synthetic retrieval contexts passed. These counts describe the fixtures, not a populated database. It does not verify claim truth, source authority, licensing, or human relevance judgments.

## Evidence and review policy

The corpus uses the existing `Source`, `KnowledgeItem`, and `KnowledgeFacet` models, evidence classifications, authenticated review workbench, audit history, and approved-only retrieval. No parallel knowledge store or automatic approval path was added.

Before a reviewer can approve a non-hypothesis record, the existing workflow requires source inspection, claim support, appropriate classification, and accurate limitations. Approval also requires a source URL and an item-level source locator. Source and knowledge item are available together through the existing knowledge detail endpoint. Authenticated admin review and meaningful decision rationale remain required.

Retrieval now rejects an otherwise approved non-hypothesis item when its source URL is absent or not HTTP(S), or when its source locator is absent. This aligns the relevance gate with the provenance expected at review. A source URL does not establish authority, and a relevance score is not confidence; a reviewer must still assess the source and claim.

Source records capture publisher, access date, inspection status, and licence status where inspected. Publication dates, authors, licences, and revisions are omitted when the source does not provide a verified value; `not_recorded` is not a licence grant. Seed summaries are original paraphrases. WCAG claims retain criterion numbers and exceptions. Official design-system recommendations remain recommendations for their documented context, not universal requirements.

The reviewed sources cover WCAG 2.2 text and non-text contrast, reflow, user text spacing, keyboard operation, focus visibility and obscuring, target size, semantic relationships, labels, consistent identification, and motion; WAI guidance on form labels, notifications, and page structure; Material Design typography roles; ONS content ordering by evidenced user needs; GOV.UK action-button wording; and scoped NN/G and Baymard UX research. The existing NN/G, Baymard, AHRQ, and WCAG seed records are retained. Each source-backed record names the criterion or section used.

## Automated validation

The corpus report contains **7 deterministic fixture-integrity checks**, including **4 source-traceability checks**. Existing synthetic relevance evaluation covers **10 contexts**, checking category and industry filtering, approval states, and stable ordering. Integration tests cover seeding, pending status, source/locator preservation, reviewer confirmation gates, evidence adapter filtering, relevance constraints, profile-based evidence use, and review history.

These checks do not prove that a source entails every paraphrase, that an item fits a specific company, that a source is licensed for reuse, or that a design will be usable or effective. No human reviewer identity, score, approval, rejection, or feedback is asserted.

## Limitations and reviewer instructions

- The 10 unlinked placeholder topics are outside the curated evidence set. Retire, replace, or research them through the existing review queue; do not mistake `pending_review` for source verification.
- Most public web references have no recorded repository revision or licence in this fixture. Inspect current terms independently before reuse beyond short original summaries.
- The NN/G web-scanning article is dated 1997 and its B2B observations are dated 2016; validate their relevance to current contexts.
- Baymard findings reflect its study populations and selected published summaries; premium underlying guidelines were not ingested.
- The AHRQ portal research applies only to the studies and populations described in that existing source entry; it does not establish requirements for general healthcare marketing sites.
- The benchmark's human evaluation remains `pending_independent_review`. This milestone does not open its sealed answer key or alter human-score artifacts.

Review each item with its linked source, verify its locator, assess the paraphrase and classification, and decide whether its scope is sufficient. Leave unverified items pending or mark them `research_required` through the current workflow. Only human-approved records may support creative recommendations.
