# M17 Stage C — Catalogue validation

## Implementation

`backend/app/typography_catalogue.py` validates typed payloads against existing
`DesignIntelligenceRecord` rows. The creation service writes only
`pending_review` records and a creation audit event in one transaction.
There is no new public endpoint or seed data in this stage.

Family names and aliases are compared using Unicode normalization, case
folding and whitespace normalization. Classification codes are unique and
immutable. Parent references must exist and cannot form cycles. Pairings
require distinct, existing family records, and duplicate family/role
relationships are rejected. Role and system references must identify families
with the requested weight and style available in at least one asset.

## Review integration

M16's review service validates the typed payload and primary source linkage
before approval. Classification ancestors and referenced families must be
approved. Required claims must have supporting citation types, and asset
claims must cite their official documentation. Hypotheses and AI drafts
cannot be approved as researched records. M16's four confirmations and
transactional audit behavior remain in effect.

The existing evidence editor validates changes to these domains before writing.
Approved dependencies cannot be archived while approved typography records
reference them. The existing conceptual typography records remain unchanged.

## Storage and limitations

No migration was added. Reference and alias checks run in application code.
The existing domain/title constraint protects exact normalized titles.
Concurrent writers could race on aliases or JSON references; validate all
future write paths through this service and assess database locking before
multi-writer deployment. No PostgreSQL concurrency test was run.

Research quality and source authority still require human inspection.
This stage uses synthetic test fixtures only. It does not verify external
font files or grant licensing permissions.

## Verification

From `backend/`:

```powershell
python -m unittest discover -s tests -p "test_typography*.py" -v
python -m unittest discover -s tests -v
```

The complete backend suite passed 126 tests with a disposable in-memory
database. Tests cover normalized duplicates, source linkage, invalid references,
classification cycles, pair duplication, approval dependencies, archival
protection, typed evidence edits and transaction rollback.
