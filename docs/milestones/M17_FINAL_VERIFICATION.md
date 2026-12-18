# M17 final verification

## Scope and baseline

Branch `codex/m17-typography-knowledge` starts at M16 commit
`c5a43e3007d3b3edb49b3212be38a95db07ce544`. M17 extends
`DesignIntelligenceRecord` with five versioned typography domains. The existing
M16 review service, audit log and source records remain authoritative. No
database migration, font binary, recommendation engine or M18 work was added.

## Stage results

| Stage | Changes and outcome |
| --- | --- |
| A | Inspected the M16 models, review workflow and seven legacy typography topics. The existing `typography` domain remains available through the dashboard catalogue API. |
| B | Added `typography_schemas.py`, architecture decisions, example JSON and schema tests. Families contain separate assets, with independent permissions, coverage and provenance. |
| C | Added `typography_catalogue.py` and integrated validation into `review_service.py` and `review_api.py`. Duplicate identities, invalid references and unsupported approvals are blocked. Tests cover rollback and dependency review. |
| D | Added the versioned seed, research notes, transfer service and explicit import script. Official metadata and license links are recorded in the research notes. Imported 30 candidates as pending. |
| E | Added `typography_api.py` and registered it in `main.py`. Authenticated search, filters, details and transactional transfer share the existing authorization system. |
| F | Added `typography-catalogue.tsx`, updated the dashboard page, review workbench and styles. Selected records open in the existing evidence review workflow. |
| G | Ran the full backend suite, frontend typecheck and production build. Visually checked desktop, tablet and mobile in an isolated deployment. |
| H | Recorded verification and operating guidance here. The dedicated branch contains the milestone commit. |

## Catalogue and review

The seed contains 13 classifications, 9 families, 3 pairings, 3 roles and 2
systems. The configured local SQLite database received all 30 as
`pending_review`. A local backup was made before import. Comparing the
pre-import snapshot with the result confirmed that every existing row was
preserved across 17 tables, including all seven legacy typography records.
Creation events were recorded in the audit log. No production approvals were
performed.

Family script coverage describes catalogue metadata. Asset script coverage
requires separate evidence and remains unknown in the seed. License states
describe the linked OFL terms and their conditions. The sources and files
should be checked before deploying a font. Pairings, intended usage and scale
values are editorial proposals. Review classifications and families before
approving dependent records.

## Verification

* Backend `python -m unittest discover -s tests -q` from `backend` passed
  132 tests, including 19 typography tests. These cover schema validation,
  reference checks, pending defaults, review gates, authorization, filters,
  transfer idempotency and rollback. Existing M16 tests passed.
* Frontend `npm run typecheck -- --incremental false` passed.
* `npm run build -- --webpack` passed in an isolated copy. Next.js warned
  about a package-lock file outside the repository during tracing. The
  existing user package-lock was left untouched.
* Browser verification used an isolated SQLite database and a local test
  administrator. The catalogue rendered at 1440 × 900, 768 × 1024 and
  390 × 844. The desktop grid showed three columns, tablet two and mobile
  one. The font detail and selected-record evidence review opened. Mobile
  document width was 375 CSS pixels within a 390-pixel viewport.
* Both `http://localhost:18765/health` and
  `http://127.0.0.1:18765/health` returned `ok`. The test backend bound
  to IPv4 loopback and the dashboard was accessed through localhost. Browser
  origins differ by host, so use one consistently for sessions. These
  checks do not establish IPv6-only behavior.

## Operation

The administrative API is under `/api/v1/typography`. List accepts
`q`, `kind`, `classification`, `script`, `asset_script`, `variable`,
`permission`, `permission_state`, `role`, `usage`, `characteristic`,
`status`, `page` and `page_size`. Asset-level conditions must match the
same asset. `GET /export` returns the versioned transfer format.
`POST /import` validates the whole batch and creates missing records as
pending. Identical IDs are skipped and conflicts roll back the batch.

To explicitly import into an existing migrated database, run from `backend`
with the intended database URL and actor identity.

```powershell
& .venv/Scripts/python.exe -m scripts.import_typography --database-url "sqlite:///./creative_directory.db" --actor "your-reviewer-name"
```

The script never approves records. Exported payloads do not transfer review
decisions. The source and evidence envelope is derived from the payload.
Review decisions and history remain in the M16 workflow.

## Remaining considerations

Font binaries and per-file glyph inventories were not inspected. Real font
previews remain a future capability and the dashboard labels its samples as
generic fallbacks. The current search filters validated JSON in application
code, which is appropriate for this small catalogue. Measure larger workloads
before adding database indexes or migrations. PostgreSQL and concurrent
imports were not exercised in this verification.
