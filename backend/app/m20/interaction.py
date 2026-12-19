"""Functional interaction pattern and user-task recommendations."""
from app.m20.contracts import M20Request
from app.m20.core import recommend_knowledge
from app.visual_intelligence.contracts import Domain


def recommend_interaction(db, request: M20Request):
    needs = set(request.interaction_needs)
    result = recommend_knowledge(db, Domain.INTERACTION, request, "pattern", "recommend_interaction",
        predicate=lambda payload: not needs or payload.attributes.category in needs)
    if result.status != "recommended":
        return result
    attrs = result.selected.payload.attributes
    return result.model_copy(update={"reasons": [*result.reasons,
        "The pattern describes user intent, state changes and feedback separately from animation."],
        "accessibility": [*attrs.keyboard, *attrs.focus_management, *attrs.screen_reader_feedback],
        "responsive": [*attrs.touch, "Keep actions available without hover at the requested viewport."]})
