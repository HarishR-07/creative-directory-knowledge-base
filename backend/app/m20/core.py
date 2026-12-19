"""Shared approved-catalogue selection helpers for M20 domain services."""
from app.visual_intelligence.catalogue import retrieve
from app.visual_intelligence.contracts import Candidate
from app.m20.recommendation_contracts import M20Recommendation
from app.visual_intelligence.service import recommend


def matches_context(payload, context):
    dimensions = (("audiences", context.audience), ("personalities", context.personality),
        ("conversions", [context.primary_conversion] if context.primary_conversion else []),
        ("density", [context.content_density] if context.content_density else []),
        ("complexity", [context.product_complexity] if context.product_complexity else []))
    for field, requested in dimensions:
        available = getattr(payload.suitability, field)
        if requested and available and not {v.casefold() for v in requested} & {v.casefold() for v in available}:
            return False
    return True


def candidate_rows(db, domain, request, kind, predicate=None):
    return [row for row in retrieve(db, [domain]) if row[1].kind == kind and
            matches_context(row[1], request.context) and (predicate is None or predicate(row[1]))]


def candidate(row):
    record_id, payload, evidence = row
    return Candidate(record_id=record_id, payload=payload, evidence=evidence, score=[],
                     limitations=list(payload.provenance.limitations))


def recommend_knowledge(db, domain, request, kind, approach, predicate=None):
    approved_rows = retrieve(db, [domain])
    rows = [row for row in approved_rows if row[1].kind == kind and matches_context(row[1], request.context)
            and (predicate is None or predicate(row[1]))]
    if approved_rows and not rows:
        return M20Recommendation(domain=domain, status="no_eligible_candidates", approach=approach,
            reasons=["Approved knowledge exists, but no record matches the supplied context or task."],
            limitations=["No suitability-compatible record was selected."])
    base = recommend(db, domain, request, kind=kind, catalogue_rows=rows)
    if base.status != "recommended":
        return M20Recommendation(domain=domain, status=base.status, approach=approach,
            reasons=base.reasons, limitations=base.missing)
    lookup = {row[0]: row for row in rows}
    candidates = [item for item in ([base.selected] if base.selected else []) + base.alternatives
                  if item.record_id in lookup]
    if not candidates:
        return M20Recommendation(domain=domain, status="no_eligible_candidates", approach=approach,
            reasons=["No approved record passed the requested contextual suitability checks."],
            limitations=["No suitable candidate was available."])
    return M20Recommendation(domain=domain, status="recommended", approach=approach,
        selected=candidate(lookup[candidates[0].record_id]),
        alternatives=[candidate(lookup[item.record_id]) for item in candidates[1:request.limit]],
        reasons=["Selected from validated, approved knowledge using brief suitability and stable catalogue ordering."],
        accessibility=["Honor the record's accessibility requirements and preserve equivalent information."],
        performance=["Verify runtime behavior on target devices; this service does not measure page performance."],
        limitations=list(candidates[0].limitations))
