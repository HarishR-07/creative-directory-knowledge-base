"""Coordinate M18/M19 visual direction with M20 recommendations."""
from app.m20.composition import recommend_composition
from app.m20.integrated_contracts import CrossDomainCheck, IntegratedExperienceResult
from app.m20.recommendation_contracts import M20Recommendation
from app.m20.interaction import recommend_interaction
from app.m20.motion import recommend_motion
from app.m20.spatial import recommend_spatial
from app.visual_intelligence.contracts import Domain
from app.visual_intelligence.direction import recommend_direction


def recommend_integrated(db, request):
    visual_context = request.visual.context
    experience_context = request.experience.context
    aligned = all(getattr(visual_context, field) == getattr(experience_context, field)
                  for field in ("business_category", "purpose", "audience", "personality"))
    aligned = aligned and request.visual.primary_conversion == experience_context.primary_conversion
    visual_density = request.visual.content_density or visual_context.content_density
    visual_complexity = request.visual.product_complexity or visual_context.product_complexity
    aligned = aligned and visual_density == experience_context.content_density
    aligned = aligned and visual_complexity == experience_context.product_complexity
    if not aligned:
        explanation = "M18/M19 and M20 requests must use the same audience, purpose, category, conversion and personality."
        visual = recommend_direction(db, request.visual)
        visual = visual.model_copy(update={"status": "policy_restricted", "selected": None,
                                           "alternatives": [], "conflicts": [explanation]})
        denied = {
            "motion": M20Recommendation(domain=Domain.MOTION, status="policy_restricted",
                approach="recommend_motion", reasons=[explanation]),
            "interaction": M20Recommendation(domain=Domain.INTERACTION, status="policy_restricted",
                approach="recommend_interaction", reasons=[explanation]),
            "spatial_storytelling": M20Recommendation(domain=Domain.SPATIAL_STORYTELLING,
                status="policy_restricted", approach="use_3d", reasons=[explanation]),
            "composition": M20Recommendation(domain=Domain.EXPERIENCE_COMPOSITION,
                status="policy_restricted", approach="compose", reasons=[explanation]),
        }
        return IntegratedExperienceResult(status="policy_restricted", visual=visual, **denied,
            conflicts=[explanation], checks=[CrossDomainCheck(rule="brief-alignment", state="conflict",
                basis="objective", explanation=explanation)])

    visual = recommend_direction(db, request.visual)
    motion = recommend_motion(db, request.experience)
    interaction = recommend_interaction(db, request.experience)
    spatial = recommend_spatial(db, request.experience)
    composition = recommend_composition(db, request.experience)
    checks = [CrossDomainCheck(rule="brief-alignment", state="pass", basis="objective",
        explanation="Visual and M20 recommendations share the same business context."),
        CrossDomainCheck(rule="evidence-traceability", state="pass" if all(
            item.selected is None or item.selected.evidence for item in (motion, interaction, spatial, composition))
            else "conflict", basis="objective", explanation="Selected M20 knowledge retains its evidence records."),
        CrossDomainCheck(rule="reduced-motion", state="pass" if motion.status != "recommended" or
            bool(motion.accessibility) else "unknown", basis="objective",
            explanation="A reduced-motion alternative must remain available when motion is selected.")]
    conflicts = []
    if motion.selected:
        attrs = motion.selected.payload.attributes
        if attrs.category == "typography_motion" and visual_context.content_density == "high":
            conflicts.append("Typography motion may reduce readability in this high-density experience.")
            checks.append(CrossDomainCheck(rule="typography-readability", state="conflict",
                basis="design_heuristic", explanation=conflicts[-1]))
        if attrs.category in {"hero_motion", "background_motion"} and attrs.repetition == "continuous":
            conflicts.append("Continuous hero or background movement can compete with primary conversion content.")
            checks.append(CrossDomainCheck(rule="conversion-attention", state="conflict",
                basis="design_heuristic", explanation=conflicts[-1]))
    if spatial.approach == "use_3d" and request.experience.performance_budget == "constrained":
        conflicts.append("A 3D recommendation conflicts with the constrained performance budget.")
        checks.append(CrossDomainCheck(rule="spatial-performance", state="conflict",
            basis="objective", explanation=conflicts[-1]))
    else:
        checks.append(CrossDomainCheck(rule="spatial-performance", state="pass", basis="objective",
            explanation="Spatial recommendation respects the supplied performance constraints."))
    statuses = [visual.status, motion.status, interaction.status, spatial.status, composition.status]
    if conflicts:
        status = "no_eligible_candidates"
    elif all(value == "recommended" for value in statuses):
        status = "recommended"
    else:
        status = next((value for value in ("policy_restricted", "capability_limited", "insufficient_request_context",
            "insufficient_approved_knowledge", "no_eligible_candidates") if value in statuses),
            "insufficient_approved_knowledge")
    return IntegratedExperienceResult(status=status, visual=visual, motion=motion, interaction=interaction,
        spatial_storytelling=spatial, composition=composition, checks=checks, conflicts=conflicts)
