# M18 Stage B implementation

## Scope and architecture

`app.typography_intelligence.catalogue.retrieve_catalogue` is a read-only
SQLAlchemy session service. Its versioned `CatalogueQuery` and
`CatalogueResult` contract reuses Stage A references, evidence, permission
states and insufficient-knowledge responses. The underlying payload remains
the M17 `typography.v1` payload in DesignIntelligenceRecord. No parallel store,
migration, endpoint or frontend change was introduced.

The reader retrieves classifications, font families and their individual
assets, pairings, role definitions and responsive systems. Pairings, roles and
systems retain their original structured values and include referenced families.
A family result includes matching assets and their individual license checks.
No candidates are ranked or selected.

## Approval and integrity

One SELECT joins current approved records, linked sources and M16 review audit
events, giving them a common statement-level read view. The latest review
event must unambiguously record an allowed transition to approved, a reviewer,
a rationale and all four M16 confirmations. Missing or conflicting evidence
fails closed. The reader reparses the payload and reuses M17 approval validation
against the in-memory snapshot. Invalid records and dependencies are removed
until the remaining graph is valid. Pending, rejected, archived, research-required,
unversioned legacy and unsupported records never become authoritative results.

Column projections and disabled autoflush keep the reader from writing or
flushing caller changes. A deterministic SHA-256 fingerprint covers eligible
record content and review attestations. The fingerprint describes the read
snapshot; a later consumer must revalidate after changes. Existing M16 review
and audit behavior is unchanged.

## Filtering and ordering

Kinds scope the records considered. Classification matches codes and ancestors,
and classification axis matches the recorded classification hierarchy.
Family names use Unicode-normalized, case-insensitive substring matching over
canonical names and aliases. Characteristic dimensions and values, usage codes,
roles, pairing family IDs and system scale use structured fields. Usage applies
to family intended usage, pairing contexts and system contexts. Family-specific
filters apply to families, role filters to roles, systems and pairing members,
and scale and pairing filters to their respective domains.

Style, weight, kind, axis, optical sizing, script, language, format,
availability and permission filters apply to individual assets. All requested
asset constraints must match the same file. Variable weight ranges are
supported. Script and language support requires documented coverage on that
file; partial, absent or family-only coverage cannot prove support. A documented
reference means the catalogue contains an asset reference and official source.
It does not establish that a file is currently downloadable or deployable.

An eligible record with a known mismatch is excluded. When the remaining
constraints match but required metadata is unknown, the record is excluded
and counted in `unknown_count`. Ineligible records are excluded before
filtering and do not contribute to that count. An empty filtered result is
`no_matches`; absence of eligible records in the requested kinds returns
`insufficient_approved_knowledge` with a Stage A response and reason code.
Results sort by kind, normalized title and ID before pagination. Page size is
bounded to 100. An out-of-range page can be empty while total remains positive.

## Evidence and licensing

Results retain complete M17 provenance, citations, claim bases, confidence and
limitations, plus M16 review identity, timestamp, note and audit ID. Claim
evidence distinguishes documented facts, editorial judgments and unknown
hypotheses. Asset-specific evidence identifies its file key where possible.
Verified license terms are projected into Stage A permission and attribution
checks with asset-specific citation links. Website, commercial website,
self-hosting, redistribution and modification remain independent. Unknown
terms remain unknown. Conditions and attribution fulfillment are never assumed,
and the reader makes no legal eligibility decision.

## Verification

* Focused catalogue tests passed 15/15.
* Complete backend suite passed 157/157, including M16 and M17 regression tests.
  The suite emitted the existing Alembic path-separator deprecation warning.
* An immutable read-only inspection found 30 structured and 7 legacy records,
  all pending review. The live reader returned
  `insufficient_approved_knowledge` with zero items and
  `no-approved-knowledge`.
* SQLite SHA-256 before and after verification was
  `B2D6B891C01F7C48B0F4E63A622AFA21D679EA69D78ACCE81CCD59DB48E0EEA7`.
  Tests used isolated in-memory databases and synthetic M16 review decisions.
* Frontend checks were unnecessary because no frontend code changed. No
  dependencies, migrations or production review decisions were added.

## Limitations and deferred work

The reader validates recorded evidence and review history. It does not fetch
sources, inspect font binaries, establish live availability or verify legal
conditions for a particular deployment. Snapshot validation currently runs in
memory and is intended for the small M17 catalogue. No public API was added.
Eligibility, ranking, pairing selection, generated scales, recommendation
explanations, integration and previews remain deferred to separately authorized
Stages C–F.
