# M17 Stage B — Typography payload architecture

## Decision

Extend `DesignIntelligenceRecord` with five domains. Store a versioned payload
in its existing `record_data` JSON column. Keep record identity, title, review
status and the primary `source_id` in the existing columns. The seven existing
`typography` topic records retain their original domain and data.

The contracts live in `backend/app/typography_schemas.py`. They validate
individual payloads and internal references. Database reference checks,
duplicate detection, review gates and API integration belong to Stage C.
No existing records have been rewritten.

| Payload kind | Record domain | Required content beyond common fields | Optional content |
| --- | --- | --- | --- |
| `font_family` | `typography_font_family` | Canonical name, classification codes, intended usage codes, assets, licensing | Aliases, foundry, designers, family version, characteristics, preview samples |
| `classification` | `typography_classification` | Code, label, classification axis | Parent code |
| `pairing` | `typography_pairing` | Primary and secondary family IDs and roles, rationale, contrast, contexts, judgment basis | Additional members |
| `role` | `typography_role` | Role style and usage notes | Family reference and optional measure within the style |
| `system` | `typography_system` | Scale type, base size, role styles, contexts, accessibility notes | Modular ratio |

Every payload requires `schema_version`, `kind`, `summary` and `provenance`.
Provenance includes basis, confidence, source citations, claim paths and
limitations. Citations require a URL, locator, source kind and local key.
The inspection date is optional for general citations and required for
verified license terms. Claim paths identify fields in the payload, with
numeric list positions such as `assets.0.weights`. Claim basis distinguishes
documentation, research, observation, practice, editorial judgment, hypothesis
and AI drafts. Stage C must check claim coverage and reviewer confirmations.

The complete required fields, constraints and defaults are available through
`TYPOGRAPHY_ADAPTER.json_schema()`. Five synthetic, schema-valid examples are
in [M17_STAGE_B_EXAMPLES.json](M17_STAGE_B_EXAMPLES.json). Example URLs,
family names and IDs are placeholders and must never be imported as research.

## Families and assets

A family has a canonical display name and one or more separately identified
assets. Each asset has an asset reference, official source, format, static or
variable kind, weights, styles, axes, optical-sizing support, subset and
script coverage. A family version and asset version can be recorded separately.
An asset reference identifies metadata or a specific upstream file. The schema
does not download, store or serve font binaries.

Static assets have one weight and style. Variable assets declare axes and
their bounds. The schema checks weight ranges, axis uniqueness, style axes
and optical sizing. Coverage records identify scripts using four-letter
codes, optional language tags, subset, evidence keys and coverage status.
Unknown coverage remains unknown. A family name does not imply that every
asset covers the same scripts.

Licensing is recorded independently at family and asset scope. Website use,
commercial website use, self-hosting, redistribution and modification each
have a verified permitted, verified restricted or unknown state. Restricted
terms require a description. Attribution has its own required, not required
or unknown state. Verified terms require a named license and a dated,
authoritative citation matching the license URL. No permission is inferred
between scopes or from an empty field.

Preview samples cover headings, body, navigation, buttons and numbers.
An asset selection must match a supported style and weight. Generic fallback
is explicit. The future UI must check the applicable usage permission and
actual asset availability before displaying an asset preview.

## Identity and references

Use the existing record UUID for family references. Normalize names using
Unicode NFKC, case folding and whitespace normalization. Stage C must compare
canonical names and aliases across family records, populate the existing
`normalized_title` consistently and use the database's domain/title unique
constraint. A conflicting alias must be resolved explicitly.

Pairings require distinct family IDs and role lists. The schema rejects
repeated IDs and duplicate roles within a member. Stage C must resolve every
ID to a `typography_font_family` record, validate its payload and require
approved dependencies before approving a pairing. Role and system family
references use the same check. Import/export must resolve portable family
identities to local IDs before committing a batch.

Classification codes identify extensible classification records. Stage C
must check uniqueness, parent existence and cycles, and validate family
classification codes against that catalogue. Variable capability remains
asset metadata, while form and usage classifications remain separate.

## Scales

Role styles carry a role, optional family ID, weight, style, pixel size range,
unitless line height, em spacing and optional character measure. Fixed sizes
use equal bounds. Fluid sizes require increasing viewport bounds. Modular
systems require a ratio above 1 and at most 2, with fixed role sizes matching
steps of the base within rounding tolerance. Fluid systems require at least
one fluid role. These values describe examples for their stated contexts.

## Search and retrieval

Searchable values are structured fields, including classification codes,
intended usages, characteristic dimensions, asset kinds and axes, script and
language coverage, license states, role keys and pairing IDs. Stage C and E
must filter asset-level conditions against the same asset. A matching script
on one asset cannot establish coverage for a different asset.

Initially use the existing domain and review-status indexes, then filter
validated JSON consistently on SQLite and PostgreSQL. Measure query volume
before adding expression indexes or relational tables. Administrative search
may include pending records. Future recommendation retrieval must require
approved records and approved dependencies, plus verified permissions for any
requested use. M18 selection logic is outside Stage B.

## M16 compatibility and versioning

`record_data_projection` adds the summary evidence envelope expected by M16
and derives `source_urls`, `source_locator`, `limitations` and
`evidence_type` from provenance. Stage C must link `source_id` to the first
citation and route all writes and approvals for these domains through the
typed validator. `parse_record_data` checks the envelope against the payload.
The existing M16 review service and audit records remain authoritative for
status and history. New records must start in `pending_review`.

The discriminator is `kind` and the explicit version is `typography.v1`.
Unknown versions and extra fields are rejected. Future incompatible changes
require a new version and an explicit conversion path. Legacy conceptual
topics remain readable through the existing catalogue API. No automatic
conversion or approval is planned.

## Database decision

No migration is needed for Stage B. The current JSON column, source foreign
key, status field and domain/title uniqueness support this design. JSON
references are application-validated rather than database foreign keys.
Stage C must check references on writes and approvals and protect approved
dependencies from invalidation. A migration should be proposed if measured
query needs or concurrency requirements demand database-enforced relations.

## Verification plan

Stage B tests exercise all five examples, round-trip projection, unknown
versions and fields, claim paths, asset and preview constraints, license
citations, duplicate names, pair membership and scale bounds.

Stage C must add database tests for duplicate identities, reference types,
missing references, classification cycles, pending defaults, atomic imports,
review gates and audit rollback. Later stages must cover search, import/export,
authorization, M16 regressions and responsive dashboard behavior.
