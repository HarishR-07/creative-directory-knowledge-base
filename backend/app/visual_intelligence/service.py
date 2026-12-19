"""Deterministic shared eligibility and contextual ordering."""
import re

from app.visual_intelligence.catalogue import retrieve
from app.visual_intelligence.contracts import Candidate, DomainDecision, ScorePart


def normalize(value):
    return "-".join(re.findall(r"[a-z0-9]+", (value or "").casefold()))


def recommend(db, domain, request, *, kind=None, predicate=None, catalogue_rows=None):
    if request.context.restrictions:
        return DomainDecision(domain=domain, status="policy_restricted",
            reasons=["Free-text restrictions require review and structured constraints."])
    if not request.context.purpose and not request.context.business_category:
        return DomainDecision(domain=domain, status="insufficient_request_context",
            reasons=["A business category or website purpose is required."], missing=["purpose or category"])
    rows = retrieve(db, [domain]) if catalogue_rows is None else [
        row for row in catalogue_rows if row[1].domain == domain]
    if not rows:
        return DomainDecision(domain=domain, status="insufficient_approved_knowledge",
            reasons=["No validated, human-approved knowledge is available."], missing=[domain.value])
    candidates, restricted, limited = [], False, False
    issues = set()
    context = request.context
    dimensions = {
        "categories": {normalize(context.business_category)} - {""},
        "purposes": {normalize(context.purpose)} - {""},
        "audiences": {normalize(v) for v in context.audience},
        "personalities": {normalize(v) for v in context.personality},
        "content": set(context.content),
        "conversions": {normalize(context.primary_conversion)} - {""},
        "density": {context.content_density} - {None},
        "complexity": {context.product_complexity} - {None},
    }
    for record_id, payload, evidence in rows:
        if kind and payload.kind != kind:
            continue
        if predicate and not predicate(payload):
            continue
        problems = payload.eligibility_issues() + payload.request_issues(request)
        if problems:
            restricted = True
            issues.update(problems)
            continue
        if set(payload.suitability.exclusions) & set.union(set(), *dimensions.values()):
            restricted = True
            continue
        if any(wanted and getattr(payload.suitability, key) and
               not wanted & {normalize(v) for v in getattr(payload.suitability, key)}
               for key, wanted in dimensions.items() if key in {"categories", "purposes"}):
            continue
        if payload.rights.state == "verified_restricted":
            restricted = True
            continue
        if request.required_permissions and (payload.rights.state != "verified_permitted"
            or not set(request.required_permissions) <= set(payload.rights.permissions)):
            restricted = True
            continue
        if not payload.required_capabilities() <= set(request.capabilities.supported):
            limited = True
            continue
        if not any(e.basis in {"verified_fact", "approved_knowledge", "design_heuristic",
                               "contextual_judgment"} for e in evidence):
            restricted = True
            continue
        parts = []
        for key, wanted in dimensions.items():
            available = {normalize(v) for v in getattr(payload.suitability, key)}
            match = sorted(available & wanted)
            parts.append(ScorePart(dimension=key, matched=match, unknown=not wanted or not available))
        # Context matches order candidates; unverified suitability stays visible.
        candidates.append(Candidate(record_id=record_id, payload=payload, evidence=evidence, score=parts,
            limitations=[*payload.provenance.limitations,
                         *("Unknown context: " + p.dimension for p in parts if p.unknown)]))
    if not candidates:
        status = "capability_limited" if limited else "policy_restricted" if restricted else "no_eligible_candidates"
        return DomainDecision(domain=domain, status=status, reasons=["No candidate passed the requested gates.", *sorted(issues)],
                              missing=[domain.value])
    candidates.sort(key=lambda c: (-sum(len(p.matched) for p in c.score), c.record_id))
    return DomainDecision(domain=domain, status="recommended", selected=candidates[0],
        alternatives=candidates[1:request.limit], reasons=[
            "Ordered by structured context matches, then stable record ID. Scores are design ordering aids."])
