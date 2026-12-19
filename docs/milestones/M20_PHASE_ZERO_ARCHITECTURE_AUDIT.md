# M20 Phase Zero — Architecture audit

## Baseline and environment

Audit baseline is M19 `9e9c0ad63928a0c3c8916a1b7c5e9d97c7c0de7f` on branch
`codex/m20-motion-3d-intelligence`. The M16 review, M17 typography knowledge,
M18 typography intelligence and M19 visual intelligence commits are present.
The independent clone was clean at audit start. GitHub DNS currently fails in
this environment (`github.com : Access is denied`); remote freshness has not
been checked and no push will be attempted until DNS and HTTPS work.

## Existing architecture

* `DesignIntelligenceRecord` already stores domain, JSON payload, review status,
  source reference and stable identity. The M19 migration added no per-domain
  tables; M16 review handles design records with human confirmations and an
  atomic audit event.
* M19 `visual_intelligence/contracts.py` provides strict versioned contracts,
  evidence/provenance, context, capability sets, suitability, rights, and
  explicit recommendation statuses. `catalogue.py` validates approved audit
  history and dependencies before retrieval; `service.py` performs
  deterministic context ordering and fails closed.
* M18 separates approved-only typography retrieval, eligibility, ranking,
  responsive systems, engine capability declarations and evaluation.
* M19 provides visual domains, a cross-domain direction coordinator, authenticated
  API routes, and a real preview/benchmark pattern. Existing component and
  interface domains cover some interaction knowledge, but not motion, stateful
  functional interactions as recommendations, 3D decisions, or narrative
  sequencing. No dedicated M20 preview or benchmark exists.
* Frontend is Next.js/React with CSS modules and a proxy to the authenticated
  API. Backend uses FastAPI, Pydantic, SQLAlchemy, Alembic and unittest.

## Proposed architecture and data decisions

Extend the existing design-record domain registry with versioned `motion`,
`interaction`, `spatial_storytelling`, and `experience_composition` payloads.
Use the existing record/source/review/audit path and approved snapshot pattern.
Keep identifiers, citations, claim provenance, uncertainty, limitations,
rights, suitability and capability requirements explicit. Motion and
interaction are distinct domains: the former describes temporal visual
behaviour; the latter describes user goal, states, triggers and responses.
3D payloads must include a 2D alternative and explicit rendering/asset costs.
Composition references approved records and defines ordered beats, stillness,
attention intent and conflict checks.

No database migration is justified for the initial M20 contracts: domain
payloads already live in the versioned JSON column, and source, status and audit
columns already support governance. Service validation and approved-snapshot
checks remain mandatory. Reconsider normalized relations only if observed query
or integrity needs cannot be safely enforced in the existing service layer.

Expose versioned, authenticated recommendation endpoints under
`/api/v1/motion` (or the existing `/api/v1/visual` prefix if that avoids
duplicated API conventions), returning explicit insufficiency, capability,
policy and no-candidate outcomes. A coordinator should consume approved M18/M19
decisions and M20 decisions, explain compatible choices and preserve partial
results; it must not claim that the engine implements a capability without an
explicit request declaration.

## Accessibility, performance and feasibility

Contracts should represent reduced-motion alternatives, keyboard and focus
behaviour, screen-reader equivalent information, touch alternatives, and
whether motion conveys essential information. Cite the relevant WCAG or
platform source in traceable provenance; do not claim conformance without
validation. Model CSS, JavaScript, Canvas and WebGL/WebGPU as implementation
approaches with payload, CPU/GPU, lazy-load and fallback considerations. These
are estimates unless measured. The intelligence recommendation is distinct
from verified engine capability.

## UI, preview and evaluation

Extend the authenticated dashboard/review patterns and create a contract-driven
preview with illustrative labels. Use CSS-only representative motion and
functional interaction demonstrations; represent 3D intent with a static
fallback unless a real renderer is warranted. Benchmark eight deterministic
business briefs and report separate dimensions; synthetic fixtures demonstrate
decision behaviour, not subjective quality. Capture desktop/tablet/mobile
layout and keyboard/reduced-motion checks when the browser runner is available.

## Risks and mitigations

* JSON cannot enforce nested references: validate on proposal, approval and
  retrieval, following M19 fail-closed semantics.
* Existing interface patterns overlap interaction: preserve M19 domain
  meaning and add functional user intent/state requirements rather than
  duplicating presentation patterns.
* 3D and scroll effects can incur substantial cost: require explicit
  justification, fallback, capability and limitations; allow abstention.
* Sparse approved knowledge is likely: do not auto-approve seed records and
  return insufficient approved knowledge honestly.
* Remote DNS is unavailable: continue local work only; do not claim remote
  freshness or push until access recovers.

## Baseline verification

Verified local branch, HEAD, clean tree, M19 parent/history and configured
remote. The original OneDrive checkout was observed separately and left
untouched. No source changes were made before this audit.
