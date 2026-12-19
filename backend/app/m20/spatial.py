"""Spatial storytelling decisions with explicit 2D alternatives."""
from app.m20.contracts import M20Request
from app.m20.recommendation_contracts import M20Recommendation
from app.m20.core import candidate_rows, recommend_knowledge
from app.visual_intelligence.catalogue import retrieve
from app.visual_intelligence.context import normalize
from app.visual_intelligence.contracts import Domain


def recommend_spatial(db, request: M20Request):
    rows = candidate_rows(db, Domain.SPATIAL_STORYTELLING, request, "pattern")
    if not rows:
        if retrieve(db, [Domain.SPATIAL_STORYTELLING]):
            return M20Recommendation(domain=Domain.SPATIAL_STORYTELLING, status="no_eligible_candidates",
                approach="prefer_2d", alternative_text="Use static photography, a labelled illustration, SVG diagram or interactive 2D explanation.",
                reasons=["No approved spatial record matches this brief; a simpler 2D approach avoids an unsupported 3D recommendation."],
                accessibility=["Keep equivalent meaning available in text and accessible 2D content."],
                performance=["Avoid adding unsubstantiated model transfer or real-time rendering cost."],
                responsive=["Use a responsive 2D explanation for " + request.target_device + "."])
        result = recommend_knowledge(db, Domain.SPATIAL_STORYTELLING, request, "pattern", "prefer_2d")
        return result.model_copy(update={"alternative_text": "Use a labelled static image or diagram with a text equivalent."})
    category = normalize(request.context.business_category).replace("-", "_")
    relevant_use_cases = {
        "saas": {"data_explanation", "education"},
        "education": {"education", "science", "editorial"},
        "healthcare": {"education", "science"},
        "finance": {"data_explanation", "education"},
        "ecommerce": {"product_visualisation", "product_exploration", "demonstration"},
        "hospitality": {"architecture", "interior", "environment"},
        "architecture": {"architecture", "interior", "spatial_storytelling"},
        "professional_services": {"spatial_storytelling", "education"},
        "creative_studio": {"brand_experience", "editorial", "spatial_storytelling"},
    }
    allowed = relevant_use_cases.get(category, set())
    if category == "saas" and not any(word in ((request.context.purpose or "") + " " +
            (request.context.business_description or "")).casefold()
            for word in ("analytics", "data visualization", "spatial model", "technical concept")):
        allowed = set()
    rows = [row for row in rows if row[1].attributes.use_case in allowed]
    if not rows:
        return M20Recommendation(domain=Domain.SPATIAL_STORYTELLING, status="no_eligible_candidates",
            approach="prefer_2d", alternative_text="Use static photography, a labelled illustration, SVG diagram or interactive 2D explanation.",
            reasons=["The brief has no approved, relevant 3D use case; a 2D treatment is the lower-complexity choice."],
            performance=["Avoid a 3D asset and real-time renderer."],
            accessibility=["Keep the same explanation available in text and accessible 2D content."],
            responsive=["Use a responsive 2D diagram or image sequence at " + request.target_device + " size."],
            limitations=["This deterministic suitability heuristic may miss a specific spatial communication need; human review is appropriate."])
    prefer_2d = (request.performance_budget == "constrained" or
                 (request.target_device == "mobile" and request.performance_budget != "generous") or
                 request.context.product_complexity == "low")
    from app.visual_intelligence.service import recommend
    # A 2D alternative may omit the renderer, while all other gates still apply.
    supported = set(request.capabilities.supported)
    alternative_request = request.model_copy(update={"capabilities": request.capabilities.model_copy(
        update={"supported": sorted(supported | {"interactive-3d"})})})
    alternative = recommend(db, Domain.SPATIAL_STORYTELLING, alternative_request,
                            kind="pattern", catalogue_rows=rows)
    if alternative.status != "recommended":
        return M20Recommendation(domain=Domain.SPATIAL_STORYTELLING, status=alternative.status,
            approach="prefer_2d", alternative_text="Use a labelled static diagram or image sequence.",
            reasons=alternative.reasons, limitations=alternative.missing)
    chosen = alternative.selected
    if not prefer_2d:
        if not chosen.payload.required_capabilities() <= supported:
            return M20Recommendation(domain=Domain.SPATIAL_STORYTELLING, status="recommended",
                selected=chosen, approach="prefer_2d", alternative_text=chosen.payload.attributes.two_d_alternative,
                reasons=["The requested 3D rendering capability is not declared; use the 2D alternative until the implementation engine supports it."],
                performance=["The 2D alternative avoids adding an unsupported rendering dependency."],
                accessibility=[chosen.payload.attributes.text_equivalent, chosen.payload.attributes.reduced_motion_alternative],
                responsive=["Adapt the 2D alternative for " + request.target_device + "."],
                limitations=["The creative 3D intent remains conditional on an explicitly declared engine capability."])
    if prefer_2d:
        return M20Recommendation(domain=Domain.SPATIAL_STORYTELLING, status="recommended",
            selected=chosen, approach="prefer_2d", alternative_text=chosen.payload.attributes.two_d_alternative,
            reasons=["Device, performance or content-complexity constraints favor a simpler 2D presentation."],
            performance=["Avoid model transfer and real-time rendering cost for this brief."],
            accessibility=["A labelled 2D alternative preserves access to the same information."],
            responsive=["Use the compact, labelled 2D presentation at " + request.target_device + " size."],
            limitations=["3D is not recommended for this brief despite related approved use-case knowledge."])
    result = recommend_knowledge(db, Domain.SPATIAL_STORYTELLING, request, "pattern", "use_3d",
        predicate=lambda payload: payload.attributes.use_case in allowed)
    if result.status == "recommended":
        attrs = result.selected.payload.attributes
        return result.model_copy(update={"reasons": [*result.reasons,
            "3D is justified only where spatial inspection or spatial relationships add communication value."],
            "performance": attrs.loading_strategy + ["Measure asset transfer and rendering cost on target hardware."],
            "accessibility": attrs.keyboard_controls + [attrs.text_equivalent, attrs.reduced_motion_alternative],
            "responsive": ["Adapt control size and scene framing for " + request.target_device + "."],
            "limitations": [*result.limitations, "Asset cost and runtime performance are not measured by this service."]})
    return result
