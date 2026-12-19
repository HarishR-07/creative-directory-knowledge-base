# M19 Stage A — shared visual foundations

## Objective and decisions

Introduce versioned visual knowledge and a shared, deterministic retrieval and
eligibility boundary. The 13 registered domain names distinguish colour
principles, palettes and semantic mappings, layout, composition, spacing and
hierarchy, imagery, art direction and image composition, semantic components
and interactions, and cross-domain directions. The registry maps domain/kind
pairs to strict payload schemas. A principle is an initial common kind.

The existing design record table stores a typed payload with an M16-compatible
evidence envelope. Proposals start pending. The existing review service
validates visual records, requires human confirmations and commits audit
events atomically. Typed evidence revisions require a new proposal. Approved
dependencies cannot be archived while referenced. Legacy rows remain readable.

The read boundary requires an approved status and an unambiguous latest
review event with all four confirmations. It validates payloads, source
linkage and references again, removing invalid dependencies. Context matching
orders eligible records deterministically. Rights and capability gates precede
ranking. Missing information remains explicit. M18 contracts remain separate.

## Files and interfaces

* `backend/app/visual_intelligence/{contracts,catalogue,service}.py` and package
  initializer provide contracts, storage adapters and selection.
* `backend/app/visual_api.py` and `main.py` register authenticated domain,
  proposal and recommendation endpoints under `/api/v1/visual`.
* `review_service.py` and `review_api.py` integrate validation and preserve
  approved evidence.
* `backend/tests/visual_fixtures.py` and `test_visual_foundations.py` use
  isolated in-memory databases.

## Verification

Seven focused tests cover registry/version rejection, evidence, approval
attestation, deterministic selection, capability/rights gates, review rollback,
authentication and M18 contract compatibility. Full backend suite passed
203 tests. The first import failed because a Pydantic helper was imported
from the wrong module. The import was corrected and tests passed on rerun.
Database hash remained unchanged. No migration or production records added.

The stage commit is identified in the final verification report. A commit
cannot include its own hash without changing that hash.
