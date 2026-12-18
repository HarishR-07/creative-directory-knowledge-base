"""Stage C orchestration. The only authoritative input is the Stage B reader."""
from typing import Literal

from pydantic import Field

from app.typography_intelligence.catalogue import CatalogueQuery, retrieve_catalogue
from app.typography_intelligence.contracts import Contract, EvidenceItem, RecommendationRequest, RecommendationResponse
from app.typography_intelligence.eligibility import Eligibility, EvaluationOptions, Gate, _evaluate_asset
from app.typography_intelligence.pairing import PairEvaluation, evaluate_pairs
from app.typography_intelligence.policy import RecommendationStatus
from app.typography_intelligence.ranking import (
    RankedCandidate, ScoringPolicy, comparison, role_evidence_for, score_candidate,
)


class EvaluationReport(Contract):
    schema_version: Literal["typography_evaluation.v1"] = "typography_evaluation.v1"
    status: Literal["evaluated", "insufficient_approved_knowledge", "no_eligible_candidates",
                    "insufficient_request_context", "policy_restricted"]
    fingerprint: str
    scoring_policy: ScoringPolicy
    notice: RecommendationResponse | None = None
    heading: list[RankedCandidate] = Field(default_factory=list)
    body: list[RankedCandidate] = Field(default_factory=list)
    pairs: list[PairEvaluation] = Field(default_factory=list)
    excluded: list[Eligibility] = Field(default_factory=list)
    evidence: list[EvidenceItem] = Field(default_factory=list)
    missing: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


def evaluate_typography(db, request: RecommendationRequest, options: EvaluationOptions | None = None,
                        policy: ScoringPolicy | None = None) -> EvaluationReport:
    """Evaluate a fresh approved snapshot. Never writes or generates a final type system."""
    options = options or EvaluationOptions()
    policy = policy or ScoringPolicy()
    # Validate again at the service boundary, including models modified after creation.
    request = RecommendationRequest.model_validate(request.model_dump())
    options = EvaluationOptions.model_validate(options.model_dump())
    policy = ScoringPolicy.model_validate(policy.model_dump())
    query = CatalogueQuery(kinds=["font_family", "pairing", "role", "system"], page_size=100)
    first = retrieve_catalogue(db, query)
    fingerprint = first.fingerprint

    def stop(status, reason, missing=()):
        notice = RecommendationResponse(status=RecommendationStatus(status), catalogue_fingerprint=fingerprint,
            rationale=reason, reason_codes=[status.replace("_", "-")], missing_information=list(missing))
        return EvaluationReport(status=status, fingerprint=fingerprint, scoring_policy=policy,
            notice=notice, missing=list(missing))

    if first.status == "insufficient_approved_knowledge":
        return stop("insufficient_approved_knowledge", "No eligible approved typography catalogue is available.",
                    ["Human review of typography records"])
    if first.total > 500:
        return stop("policy_restricted", "Catalogue exceeds the Stage C evaluation limit.", ["A smaller catalogue scope"])
    items = list(first.items)
    for page in range(2, (first.total + 99) // 100 + 1):
        result = retrieve_catalogue(db, query.model_copy(update={"page": page}))
        if result.fingerprint != fingerprint or result.total != first.total:
            return stop("insufficient_approved_knowledge", "The approved catalogue changed during evaluation.",
                        ["Retry against a stable catalogue"])
        items.extend(result.items)
    families = {i.record.reference.record_id: i.record for i in items if i.record.reference.kind == "font_family"}
    if not families:
        return stop("insufficient_approved_knowledge", "No approved font families are available.",
                    ["Approved font family records"])
    if len(families) > 100 or sum(len(f.payload.assets) for f in families.values()) > 2000:
        return stop("policy_restricted", "Catalogue exceeds the Stage C family or asset limit.", ["A smaller catalogue scope"])
    if not any((request.organization_type, request.website_purpose, request.audience, request.brand_personality,
                request.visual_direction, request.preferred_families)):
        return stop("insufficient_request_context", "Provide context for meaningful suitability comparison.",
                    ["Purpose, audience, personality, visual direction or family preference"])

    roles = [i.record for i in items if i.record.reference.kind in {"role", "system", "pairing"}]
    pairs = [i.record for i in items if i.record.reference.kind == "pairing"]
    ranked = {options.heading.role: [], options.body.role: []}
    excluded = []
    evidence = {e.id: e for i in items for e in i.record.evidence}
    for item in items:
        if item.record.reference.kind != "font_family":
            continue
        for asset in item.matching_assets:
            license = next(l for l in item.asset_licenses if l.asset_key == asset.key)
            for need in (options.heading, options.body):
                result = _evaluate_asset(item.record, asset, license, need, request, options)
                evidence.update({e.id: e for e in result.evidence})
                if result.outcome != "eligible":
                    excluded.append(result)
                    continue
                if not role_evidence_for(item.record, need, roles):
                    result = result.model_copy(update={"outcome": "needs_review", "gates": [
                        *result.gates, Gate(name="role_intent", state="unknown",
                            reason="No approved evidence for this typography role")]})
                    excluded.append(result)
                    continue
                score = score_candidate(item.record, result, need, request, roles, policy)
                ranked[need.role].append(RankedCandidate(eligibility=result, score=score))

    def order(candidates):
        candidates.sort(key=lambda c: (-c.score.total, c.eligibility.family_id, c.eligibility.asset_key))
        for index, candidate in enumerate(candidates):
            adjacent = []
            if index:
                adjacent.append(comparison(candidate.score, candidates[index - 1].score, "preceding candidate"))
            if index + 1 < len(candidates):
                adjacent.append(comparison(candidate.score, candidates[index + 1].score, "following candidate"))
            candidate.comparison = " ".join(adjacent) or "No adjacent candidate."
        return candidates

    headings, bodies = order(ranked[options.heading.role]), order(ranked[options.body.role])
    pairings = evaluate_pairs(headings, bodies, families, pairs, request, options, policy)
    for index, pair in enumerate(pairings):
        evidence.update({e.id: e for e in pair.evidence})
        adjacent = []
        if index:
            adjacent.append(comparison(pair.score, pairings[index - 1].score, "preceding pairing"))
        if index + 1 < len(pairings):
            adjacent.append(comparison(pair.score, pairings[index + 1].score, "following pairing"))
        pair.comparison = " ".join(adjacent) or "No adjacent pairing."
    if not headings or not bodies:
        uncertain = any(e.outcome == "needs_review" for e in excluded)
        status = "insufficient_approved_knowledge" if uncertain else "no_eligible_candidates"
        report = stop(status, "At least one required role lacks an eligible asset.",
                      ["Resolve asset evidence and licensing gaps"] if uncertain else [])
    else:
        report = EvaluationReport(status="evaluated", fingerprint=fingerprint, scoring_policy=policy)
    report.heading = headings[:options.limit]
    report.body = bodies[:options.limit]
    report.pairs = pairings[:options.limit]
    report.excluded = sorted(excluded, key=lambda e: (e.role, e.family_id, e.asset_key))
    report.missing = sorted(set(report.missing + [m for c in [*headings, *bodies] for m in c.score.missing] +
                                [m for e in excluded for m in e.licensing.missing] +
                                [g.reason for e in excluded for g in e.gates if g.state == "unknown"]))
    if headings and bodies and not pairings:
        report.missing.append("No distinct-family pairing has documented shared scripts and supported pairing evidence or contrast.")
    report.limitations = [
        "Scores describe recorded contextual matches and design judgments, not measured readability.",
        "Format checks use declared project support. Live availability and browser behavior are unverified.",
        "License conditions are self-reported when confirmed. Obtain appropriate review for deployment.",
        "Responsive systems and accessibility compliance require separate evaluation.",
        *["Unresolved accessibility constraint: " + c for c in request.accessibility_constraints],
    ]
    needed = {id for c in [*report.heading, *report.body] for p in c.score.parts for id in p.evidence_ids}
    needed.update(id for pair in report.pairs for p in pair.score.parts for id in p.evidence_ids)
    needed.update(e.id for pair in report.pairs for e in pair.evidence)
    needed.update(e.id for pair in report.pairs for c in (pair.heading_eligibility, pair.body_eligibility)
                  for e in c.evidence)
    needed.update(e.id for c in [*report.heading, *report.body] for e in c.eligibility.evidence)
    needed.update(e.id for c in report.excluded for e in c.evidence)
    report.evidence = [evidence[id] for id in sorted(needed) if id in evidence]
    return report
