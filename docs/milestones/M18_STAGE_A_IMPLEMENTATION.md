# M18 Stage A implementation

## Scope

Stage A adds pure Pydantic contracts and policy validation under
`backend/app/typography_intelligence/`. It uses M17 record IDs, role names,
font axes, size bounds and citation models. It performs no database access,
retrieval, ranking, pairing selection or recommendation generation.

## Contracts

* `RecommendationRequest` accepts optional organization, purpose, audience,
  personality, visual direction, language/script requirements, deployment
  context, usage requirements, responsive bounds, accessibility constraints
  and preferred/excluded family IDs. Empty context is valid and remains
  unknown. Contradictory preferences, malformed tags and incomplete viewport
  bounds are rejected.
* `RecommendationResponse` contains status, policy version, catalogue
  fingerprint, selected direction, alternatives, evidence, rationale,
  confidence, limitations, missing information and reason codes. A recommended
  result requires a direction and a SHA-256-shaped fingerprint. Other statuses
  require reasons and prohibit selections.
* A direction contains heading and body role selections, optional approved
  pairing and role references, responsive plan and explanations. Each role
  identifies an approved family and one specific asset, its weight, style,
  axes and claimed scripts/languages. Asset snapshots carry capability-specific
  evidence IDs. These are assertions pending verification against the catalogue.
* Responsive plans carry fixed, modular or fluid sizes, base size, ratio when
  applicable, ordered breakpoints, line height, tracking, measure and
  accessibility notes. Role coverage and weights must agree with selections.
  Modular steps and fluid bounds are validated. No scale is generated.

## Vocabulary

| Status | Meaning |
| --- | --- |
| `recommended` | A supplied direction meets the contract. |
| `insufficient_approved_knowledge` | Approved knowledge is inadequate. |
| `no_eligible_candidates` | Approved candidates cannot meet constraints. |
| `insufficient_request_context` | Missing context prevents a decision. |
| `policy_restricted` | Policy prevents a decision. |

Confidence is `unknown`, `low`, `medium` or `high`. It is distinct from
a future ranking score. `typography_request.v1`, `typography_decision.v1`
and `typography-policy.v1` identify the contracts and policy.

## Evidence and approval

Evidence classes are `verified_fact`, `approved_knowledge`,
`design_heuristic`, `contextual_judgment` and `unknown_or_unverified`.
The first two require an explicitly approved record, kind, claim path and
citations. Facts additionally require a dated authoritative citation.
Asset capability evidence must match the selected family and asset key.
Weights, styles, axes, coverage, availability and licensing require explicit
support. A family-level assertion cannot establish file-level coverage.
Explanations cannot relabel evidence as a different class.

These checks validate the shape and internal consistency of supplied data.
They cannot establish that a caller's asserted approval, source or fingerprint
is genuine. Stage B must read current records from the database, validate
their contents and status, and bind each claim to the actual M17 asset and
citation before any authoritative use. Pending records cannot serve as
authoritative evidence. No review status is changed here.

## Licensing

Website, commercial website, self-hosting, redistribution and modification
are independent dimensions. Each uses `verified_permitted`,
`verified_restricted` or `unknown`. Attribution has its own required,
not-required or unknown state. Assessments also record restrictions and
whether conditions have been satisfied. Eligibility requires permitted
states for every required dimension, satisfied conditions and known,
fulfilled attribution. Restricted or unknown permissions cannot establish
eligibility. This conservative contract leaves restricted-use exceptions for
a future reviewed policy. Technical suitability is separate from licensing.

`RecommendationExchange` validates a supplied response against the request,
including explicitly required permissions, scripts, languages and exclusions.
Unspecified usage flags remain unknown. Eligibility is scoped to the declared
requirements, never a general license clearance.

## Examples

A valid request and an insufficient-knowledge response follow. The current
catalogue has no approved typography records.

```json
{
  "schema_version": "typography_request.v1",
  "website_purpose": "Public library information",
  "required_languages": ["en"],
  "required_scripts": ["Latn"],
  "usage": {"commercial": false}
}
```

```json
{
  "schema_version": "typography_decision.v1",
  "policy_version": "typography-policy.v1",
  "status": "insufficient_approved_knowledge",
  "rationale": "No approved font families are available.",
  "reason_codes": ["no-approved-family"],
  "confidence": "unknown",
  "missing_information": ["Review approved catalogue coverage."]
}
```

The following recommended response is entirely synthetic. Its example.org
citation and IDs are test placeholders and do not identify approved records.

```json
{
  "status": "recommended",
  "selected": {
    "id": "direction-one",
    "name": "Synthetic direction",
    "roles": [
      {
        "family": {
          "record_id": "00000000-0000-4000-8000-000000000001",
          "kind": "font_family",
          "review_status": "approved"
        },
        "asset": {
          "key": "regular",
          "kind": "static",
          "weights": [
            400
          ],
          "styles": [
            "normal"
          ],
          "coverage": [
            {
              "script": "Latn",
              "languages": [
                "en"
              ]
            }
          ],
          "evidence": {
            "weights": [
              "asset-facts"
            ],
            "styles": [
              "asset-facts"
            ],
            "coverage": [
              "asset-facts"
            ],
            "licensing": [
              "asset-facts"
            ],
            "availability": [
              "asset-facts"
            ]
          }
        },
        "weight": 400,
        "style": "normal",
        "scripts": [
          "Latn"
        ],
        "languages": [
          "en"
        ],
        "technical": "suitable",
        "licensing": {
          "eligibility": "eligible",
          "required_dimensions": [
            "website"
          ],
          "checks": [
            {
              "dimension": "website",
              "state": "verified_permitted",
              "evidence_ids": [
                "asset-facts"
              ]
            },
            {
              "dimension": "commercial_website",
              "state": "unknown",
              "evidence_ids": []
            },
            {
              "dimension": "self_hosting",
              "state": "unknown",
              "evidence_ids": []
            },
            {
              "dimension": "redistribution",
              "state": "unknown",
              "evidence_ids": []
            },
            {
              "dimension": "modification",
              "state": "unknown",
              "evidence_ids": []
            }
          ],
          "attribution": {
            "state": "not_required",
            "evidence_ids": [
              "asset-facts"
            ]
          }
        },
        "role": "h1"
      },
      {
        "family": {
          "record_id": "00000000-0000-4000-8000-000000000001",
          "kind": "font_family",
          "review_status": "approved"
        },
        "asset": {
          "key": "regular",
          "kind": "static",
          "weights": [
            400
          ],
          "styles": [
            "normal"
          ],
          "coverage": [
            {
              "script": "Latn",
              "languages": [
                "en"
              ]
            }
          ],
          "evidence": {
            "weights": [
              "asset-facts"
            ],
            "styles": [
              "asset-facts"
            ],
            "coverage": [
              "asset-facts"
            ],
            "licensing": [
              "asset-facts"
            ],
            "availability": [
              "asset-facts"
            ]
          }
        },
        "weight": 400,
        "style": "normal",
        "scripts": [
          "Latn"
        ],
        "languages": [
          "en"
        ],
        "technical": "suitable",
        "licensing": {
          "eligibility": "eligible",
          "required_dimensions": [
            "website"
          ],
          "checks": [
            {
              "dimension": "website",
              "state": "verified_permitted",
              "evidence_ids": [
                "asset-facts"
              ]
            },
            {
              "dimension": "commercial_website",
              "state": "unknown",
              "evidence_ids": []
            },
            {
              "dimension": "self_hosting",
              "state": "unknown",
              "evidence_ids": []
            },
            {
              "dimension": "redistribution",
              "state": "unknown",
              "evidence_ids": []
            },
            {
              "dimension": "modification",
              "state": "unknown",
              "evidence_ids": []
            }
          ],
          "attribution": {
            "state": "not_required",
            "evidence_ids": [
              "asset-facts"
            ]
          }
        },
        "role": "body"
      }
    ],
    "responsive": {
      "scale": "fixed",
      "base_px": 16,
      "roles": [
        {
          "role": "h1",
          "size": {
            "min_px": 32,
            "max_px": 32
          },
          "weight": 400,
          "line_height": 1.5
        },
        {
          "role": "body",
          "size": {
            "min_px": 16,
            "max_px": 16
          },
          "weight": 400,
          "line_height": 1.5
        }
      ],
      "accessibility_notes": [
        "Test text resizing"
      ]
    },
    "explanations": [
      {
        "text": "Synthetic file facts",
        "classification": "verified_fact",
        "evidence_ids": [
          "asset-facts"
        ]
      }
    ],
    "confidence": "medium"
  },
  "evidence": [
    {
      "id": "asset-facts",
      "classification": "verified_fact",
      "statement": "Synthetic file facts",
      "record_id": "00000000-0000-4000-8000-000000000001",
      "record_kind": "font_family",
      "review_status": "approved",
      "asset_key": "regular",
      "claim_path": "assets.0",
      "capabilities": [
        "weights",
        "styles",
        "coverage",
        "licensing",
        "availability"
      ],
      "sources": [
        {
          "key": "official",
          "url": "https://example.org/font",
          "locator": "Synthetic asset metadata",
          "source_kind": "official_documentation",
          "checked_on": "2026-01-01"
        }
      ],
      "confidence": "medium"
    }
  ],
  "catalogue_fingerprint": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "rationale": "Synthetic example"
}
```

## Compatibility and verification

M17 schemas and database records are unchanged. JSON round trips retain
versioned fields. Unknown versions and extra fields are rejected. Existing
M17 review and API contracts remain unchanged. No frontend integration or
migration is required.

The focused contract suite passed 10 tests. The complete backend suite passed
142 tests, including the existing M17 and M16 tests. The local SQLite file
SHA-256 was unchanged before and after testing. Frontend checks were not run
because no frontend contract or code changed. The full suite emitted the
existing Alembic path-separator deprecation warning.

## Deferred work

Stage B would implement the approved-only catalogue reader. Stage C would
evaluate eligibility, ranking and pairings. Stage D would generate responsive
systems and explanations. Stage E would consider API and creative-engine
integration. Stage F would consider previews and evaluation. Each requires
separate approval.
