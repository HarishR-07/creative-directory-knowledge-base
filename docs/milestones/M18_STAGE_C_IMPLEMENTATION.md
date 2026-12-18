# M18 Stage C implementation

## Scope and entry point

`app.typography_intelligence.evaluation.evaluate_typography` accepts a
SQLAlchemy session, Stage A `RecommendationRequest`, typed `EvaluationOptions`
and an optional project-controlled `ScoringPolicy`. It reads through Stage B
only. It returns a versioned `EvaluationReport` with separate heading/body
rankings, pairing comparisons, excluded candidates and supporting evidence.
It does not create a final Stage A recommended direction or a responsive scale.

## Eligibility

The reader checks the current M16 approval and M17 evidence through Stage B.
Each role is evaluated against a single font asset. Weight instances or a
documented weight axis, style, kind, axis ranges, optical sizing, requested
subset and file version, and the declared project formats are checked.
Required scripts and languages need
documented file-specific coverage with dated official evidence. Family-level
coverage and partial or missing coverage cannot establish support. Role
intent needs an evidenced family usage, role/system definition or pairing
member assignment before a candidate can be ranked.

The caller supplies supported formats and a deployment context. Missing
format support, unresolved deployment context, unknown commercial use,
unverified evidence and free-text accessibility constraints require review.
The request's deployment context may use the exact values `self_hosted`,
`hosted_service` or `bundled_distribution`, with spaces or hyphens normalized.
Conflicting declarations require review. No capability fallback is implicit.
The format check uses declared project support and a recorded asset reference.
It does not establish live availability or browser compatibility.

## Licensing

Stage A permission dimensions and required-permission policy are used.
Website permission is always required. Commercial use, self-hosting,
redistribution and modification are independent. Self-hosted deployment
requires self-hosting permission and bundled distribution requires
redistribution permission. A required restricted permission disqualifies the
file. Unknown terms, attribution or unresolved conditions require review.
`UseConfirmation` can record self-reported fulfillment for one family and
asset. It cannot override restricted or unknown permissions. These declarations
are not independent legal verification. Only eligible files enter rankings.
Technical suitability and license status remain separate in the output.

## Suitability and ranking

The default `ScoringPolicy` is versioned in project code and can be supplied
by trusted callers. Score parts are design heuristics. The evidence attached
to each part retains its original factual or judgment classification.

| Dimension | Maximum | Rule |
| --- | ---: | --- |
| Role | 30 | Direct role intent earns 30; generic usage earns 75% by default |
| Purpose | 18 | Exact normalized organization/purpose to recorded usage |
| Audience | 8 | Configured audience-to-usage heuristic |
| Personality | 12 | Exact normalized personality or formality characteristic |
| Visual direction | 10 | Exact normalized characteristic or classification |
| Preference | 8 | Explicit preferred family |

The generic role fraction is configurable. Multiple requested values earn the fraction with supported matches. Missing
information earns zero for that dimension and is reported. The default
audience heuristic maps developers to code, readers to body-text and interface
users to interface. These are design assumptions for comparison, not claims
about individual readers. Confidence is not converted into a numerical score.
Scoring requires evidenced fields and does not use font names as proxies for
suitability. Equal totals sort by family ID and asset key. Adjacent comparisons
show component differences or the stable tie-break.

## Pairings

Approved pairing records must resolve to eligible families with matching
recorded roles and evidence for the rationale. Generated combinations require
distinct approved families, evidenced role intent and differing evidenced
classifications or characteristics. Both kinds require documented shared script
coverage on the selected files. Each pair retains both file eligibility results,
role scores, evidence and limitations. A generated combination is labelled
`generated_heuristic` and has no pairing record or independent approval.

Pair scores add the two role scores, 12 points for an approved pairing,
5 for evidenced contrast and 8 for an evidenced exact context match.
The latter three weights are configurable. The reader compares compatible
files in stable score/identity order and retains one file combination per
ordered family pair. Pair ties sort by family and asset identifiers.

## Evidence and insufficient knowledge

The report carries Stage B evidence plus file-specific evidence bindings.
Design judgments remain labelled as such. Missing records produce a Stage A
insufficient-knowledge notice, and missing comparison context produces an
insufficient-context notice. If a required role has no eligible file, the
report distinguishes known failures from unresolved evidence. Partial role
rankings may be returned for inspection. A changed catalogue fingerprint
during pagination causes evaluation to stop. The service limits evaluation to
500 records, 100 families and 2,000 assets.

## Verification

* Focused Stage C tests passed 17/17.
* Complete backend suite passed 174/174, with the existing Alembic
  path-separator deprecation warning.
* Repeated evaluations produced identical serialized results in isolated tests.
* Immutable read-only evaluation of the live database returned
  `insufficient_approved_knowledge` with zero headings, bodies and pairs.
  All 30 structured and 7 legacy typography records remain pending review.
* Database SHA-256 remained
  `B2D6B891C01F7C48B0F4E63A622AFA21D679EA69D78ACCE81CCD59DB48E0EEA7`.
  No migrations, production approvals or dependencies were added.

## Limitations

Scores express policy judgments and require design review. Exact matching
leaves unstructured context unresolved. Coverage is limited to documented
metadata, and licensing confirmations are self-reported. No live font,
browser, legal or accessibility verification is performed. Responsive system
generation, final direction assembly, integration and previews remain deferred
to separately authorized stages D–F.
