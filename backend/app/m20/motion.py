"""Context-sensitive motion recommendation service."""
from app.m20.contracts import M20Request
from app.m20.recommendation_contracts import M20Recommendation
from app.m20.core import recommend_knowledge
from app.visual_intelligence.contracts import Domain


def recommend_motion(db, request: M20Request):
    result = recommend_knowledge(db, Domain.MOTION, request, "technique", "recommend_motion")
    if result.status != "recommended":
        return result
    attrs = result.selected.payload.attributes
    if request.target_device == "mobile" and attrs.repetition == "continuous":
        return M20Recommendation(domain=Domain.MOTION, status="no_eligible_candidates", approach="recommend_motion",
            reasons=["Continuous motion is unsuitable for this mobile brief without a bounded, user-controlled alternative."],
            accessibility=attrs.accessibility, performance=attrs.performance,
            responsive=["Use a still state or finite touch-triggered behavior."],
            limitations=["The approved technique repeats continuously."])
    reasons = list(result.reasons)
    accessibility = list(attrs.accessibility)
    if request.reduced_motion:
        reasons.append("Reduced motion is requested; use the record's non-motion alternative.")
        accessibility.append("Alternative: " + attrs.reduced_motion_alternative)
    responsive = attrs.responsive + (["Use touch-triggered feedback; do not depend on hover."]
        if request.target_device == "mobile" else ["Retain equivalent state feedback at the selected viewport."])
    return result.model_copy(update={"reasons": reasons, "accessibility": accessibility,
        "performance": attrs.performance, "responsive": responsive})
