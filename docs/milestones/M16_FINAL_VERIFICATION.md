# M16 final verification

## Scope

The administrative review workflow covers KnowledgeItem, DesignIntelligenceRecord,
Technology and IndustryProfile. The implementation is on
`codex/m16-unified-review`, based on
`8d581018087cc099b1de09da17ddcd757deb5d1a`. M17 remains outside this milestone.

## Architecture and storage

`app.review_service` owns transitions, evidence checks and the transaction.
The authenticated API in `app.review_api` provides a combined queue, detail,
history, evidence editing and decisions. The existing knowledge and motion
decision endpoints delegate to the same service.

Each decision writes an audit event with the entity type and ID, actor,
timestamp, previous and new statuses, rationale and confirmation fields.
Knowledge decisions also write the existing `ReviewHistory` row in the same
transaction. A failure rolls back the status, history and audit writes.

The history endpoint reads knowledge events from `ReviewHistory`, preserving
legacy rows without duplicating their audit events. For other entities it reads
review events from `AuditLog`, including historical motion review events.
Responses expose a common actor, timestamp, action and transition format.
Older events may lack a note or confirmation fields. Evidence edits generate
separate audit events and do not appear as review decisions.

No schema migration or backfill was needed. The existing Alembic head remains
0008. The legacy knowledge history and audit tables are retained.

## Evidence rules

All approvals require a rationale and four reviewer confirmations covering
source inspection, claim support, classification and limitations.

- Knowledge requires a valid classification and, except for explicitly labelled
  hypotheses, a linked HTTP(S) source and item locator. Hypotheses remain
  excluded from factual evidence retrieval.
- Design records require a summary, evidence type, limitations, a linked source
  among the cited URLs and a source locator. Drafts and research topics require
  classification before approval.
- Technology requires an official documentation URL, matching cited and linked
  source, locator, summary, tradeoffs and evidence type.
- Industry profiles require scope, category and decision patterns. Each pattern
  must reference approved, traceable, non-hypothesis knowledge that passes the
  existing category and topical relevance checks. Context facets are checked
  when available.

Source authority and claim support still require human inspection. URL checks
do not fetch or independently verify source content. Incomplete records remain
in their current state and may be sent for research. Administrators can edit
pending evidence with a rationale. Approved evidence must be archived before
editing and returning to review.

## API and dashboard

All review routes require administrator authentication.

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/api/v1/reviews` | Filter and paginate the queue |
| GET | `/api/v1/reviews/{kind}/{id}` | Inspect evidence and provenance |
| GET | `/api/v1/reviews/{kind}/{id}/history` | Read review history |
| POST | `/api/v1/reviews/{kind}/{id}/decision` | Record a decision |
| PATCH | `/api/v1/reviews/{kind}/{id}/evidence` | Edit unapproved evidence |

Kinds are `knowledge`, `design`, `technology` and `industry`.
The dashboard provides filters, evidence and source links, history, rationale,
approval checks and evidence editing. Structured catalogue evidence is edited
as JSON. Invalid decisions return 409 or 422 and leave the record unchanged.

## Verification

Commands were run from the indicated directories with local dependencies.

| Check | Command or procedure | Result |
| --- | --- | --- |
| Backend, `backend/` | `python -m unittest discover -s tests -v` | 113 tests passed |
| Review tests, `backend/` | `python -m unittest discover -s tests -p "test_review*.py" -v` | Passed during development |
| Migration, `backend/` | `python -m alembic history`, `upgrade 0008`, `current`, `downgrade -1`, `current`, `upgrade head`, `current` | Passed on a new disposable SQLite database |
| TypeScript, `frontend/` | `npm run typecheck -- --incremental false` | Passed |
| Production build | `npm run build -- --webpack` in an isolated frontend copy | Passed |
| Authentication and proxy | Local backend and Next.js with disposable data and temporary credentials | Health 200, localhost login 200, queue 200 for each kind, no cookie 401 |
| Origin protection | Login with `127.0.0.1` frontend origin and a mismatched origin | Both 403 |
| Visual inspection | Browser at 1440×900, 1024×768 and 390×844 | Queue and evidence detail inspected; final evidence editor also inspected on mobile |

The documented development frontend origin is `http://localhost:3000`.
The isolated visual run used `http://localhost:3001` because port 3000 was
occupied. The backend remained at `http://127.0.0.1:8000`. Next.js normalized
the request origin to localhost in the tested configuration, so a browser
frontend at 127.0.0.1 was rejected by the existing origin check. Use localhost
consistently. No security controls were relaxed.

Tests cover four-entity approvals, authorization, invalid evidence, state
transitions, legacy history, audit attribution, evidence editing and rollback.
No working database was migrated or seeded.

## Limitations

The visual run used Chromium's viewport override and local seeded data.
Production HTTPS, PostgreSQL concurrency and deployment were not tested.
Catalogue evidence can require additional research and explicit locators before
approval. There is no configured standalone frontend lint command.
