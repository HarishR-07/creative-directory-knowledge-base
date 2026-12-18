# M18 Stage E implementation

## Integration

The Creative Engine exposes an opt-in `EngineTypographyRequest` and
`EngineTypographyResponse` through `request_typography`. The adapter calls
the Stage D service and never queries knowledge tables directly. The
authenticated `POST /api/v1/creative/typography` endpoint uses the same
interface. The existing blueprint request also accepts
`typography_intelligence`. When supplied, explicit brief fields fill missing
context and a successful system is projected into the existing blueprint
typography fields. The full, precise system remains in the attached response.
Without opt-in, the existing API response shape and behavior are preserved.
Failed decisions retain the legacy blueprint proposal and report the failure
in the opt-in response.

## Capabilities and output

`typography_capabilities.v1` declares formats, weights, variable fonts,
scripts, fluid sizing, breakpoints, output formats, fallback support and
text-resizing/spacing support. Missing required capabilities return
`policy_restricted` with `requires_new_capability`. Supported requests may
return `supported_with_limitations` for manual fallback or contrast review.
Knowledge failures retain the Stage A status. Integration errors return a
sanitized insufficient-knowledge response. Versions and inputs are validated.

The default output is `typography_tokens.v1`. CSS custom properties are
produced only on explicit request. CSS strings are escaped, role names are
validated, and font URLs and `@font-face` rules are never emitted. Script
properties describe explicitly checked alternate assets. No assets are
downloaded or loaded.

## Verification

Eight focused integration tests passed, including authenticated endpoint,
version rejection, capability negotiation, CSS and token output, deterministic
results, failure handling, opt-in blueprint projection and legacy behavior.
The existing Creative Engine suite passed 31/31 and design-system tests passed
6/6. The first endpoint fixture used a thread-bound SQLite connection and
failed at teardown. The fixture now uses a thread-safe disposable database and
per-request sessions; the rerun passed.

No production data, migrations or external services were used.
