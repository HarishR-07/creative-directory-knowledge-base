"""Narrative pacing and reduced-motion composition recommendation."""
from app.m20.contracts import M20Request
from app.m20.core import recommend_knowledge
from app.visual_intelligence.contracts import Domain


def recommend_composition(db, request: M20Request):
    result = recommend_knowledge(db, Domain.EXPERIENCE_COMPOSITION, request, "composition", "compose")
    if result.status != "recommended":
        return result
    attrs = result.selected.payload.attributes
    high = sum(beat.motion_intensity == "high" for beat in attrs.beats)
    conflict = ["High-motion beats may compete with content hierarchy."] if high else []
    return result.model_copy(update={"reasons": [*result.reasons,
        "Approved ordered beats define opening, discovery, interaction and conversion intent."],
        "accessibility": ["Use the documented reduced-motion sequence."],
        "performance": ["Avoid simultaneous continuous effects; lazy-load optional spatial assets."],
        "responsive": ["Preserve beat order and access on " + request.target_device + "."],
        "limitations": [*result.limitations, *conflict, *attrs.conflicts]})
