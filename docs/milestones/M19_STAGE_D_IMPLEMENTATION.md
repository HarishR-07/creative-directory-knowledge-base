# M19 Stage D — imagery and art direction

## Objective and architecture

Add image category and asset metadata, art-direction treatment and composition
schemas. Art direction can describe a treatment without selecting an asset and
can reference approved palette and layout records. Crops use normalized
rectangles and must preserve their focal region. Recorded dimensions support
aspect checks and budget observations.

An asset reference requires verified, cited rights and known attribution.
Reference-only and unknown rights cannot be selected for use. Requested
permissions and image capabilities are checked by the shared service.
Metadata does not establish live file availability. No files are fetched,
generated or distributed.

## Files and interfaces

* `visual_intelligence/imagery.py` adds image, art-direction and crop contracts,
  observations and the direction service.
* Package registration and `visual_api.py` expose authenticated
  `POST /api/v1/visual/imagery/art-direction`.
* `tests/test_visual_imagery.py` covers crops, rights, capabilities,
  provenance and deterministic direction selection.

## Verification

Six focused tests and the full backend suite of 220 tests passed.
No production records, assets or migrations were added. Real file inspection,
rights review and image delivery require a future implementation.
The exact commit hash is recorded in the final verification report.
