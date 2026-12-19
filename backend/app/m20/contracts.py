"""Versioned, evidence-carrying M20 knowledge and request contracts."""
from typing import Annotated, Literal

from pydantic import Field, model_validator

from app.visual_intelligence.contracts import (
    Candidate, Code, Context, Contract, Domain, RecordId, VisualPayload, VisualRequest, register,
)


class MotionAttributes(Contract):
    category: Literal[
        "micro_interaction", "hover_feedback", "button_feedback", "navigation_transition",
        "page_transition", "scroll_reveal", "section_transition", "loading_state",
        "progress_indicator", "status_feedback", "data_visualisation", "product_demonstration",
        "hero_motion", "background_motion", "typography_motion", "editorial_storytelling",
        "spatial_depth",
    ]
    purpose: Code
    trigger: Code
    duration_ms: Annotated[int | None, Field(ge=0, le=5000)] = None
    delay_ms: Annotated[int | None, Field(ge=0, le=5000)] = None
    easing: str | None = Field(default=None, max_length=120)
    direction: Code | None = None
    distance_px: Annotated[float | None, Field(ge=0, le=2000)] = None
    scale: Annotated[float | None, Field(gt=0, le=10)] = None
    opacity_from: Annotated[float | None, Field(ge=0, le=1)] = None
    opacity_to: Annotated[float | None, Field(ge=0, le=1)] = None
    rotation_degrees: Annotated[float | None, Field(ge=-360, le=360)] = None
    stagger_ms: Annotated[int | None, Field(ge=0, le=2000)] = None
    repetition: Literal["once", "while_active", "finite", "continuous"] = "once"
    playback: Literal["automatic", "user_controlled", "state_driven"] = "state_driven"
    interaction_state: Code | None = None
    reduced_motion_alternative: str = Field(min_length=1, max_length=1000)
    accessibility: list[str] = Field(min_length=1, max_length=20)
    performance: list[str] = Field(min_length=1, max_length=20)
    responsive: list[str] = Field(min_length=1, max_length=20)
    inappropriate_contexts: list[str] = Field(default_factory=list, max_length=20)
    implementation: list[str] = Field(default_factory=list, max_length=20)

    model_config = {"extra": "forbid", "str_strip_whitespace": True, "allow_inf_nan": False}


class InteractionTransition(Contract):
    from_state: Code
    action: Code
    to_state: Code
    feedback: str = Field(min_length=1, max_length=500)


class InteractionAttributes(Contract):
    category: Literal[
        "navigation", "form", "content_disclosure", "search", "filter", "sorting",
        "pagination", "commerce", "booking", "enquiry", "data_exploration", "dashboard",
    ]
    user_intent: str = Field(min_length=1, max_length=1000)
    states: list[Code] = Field(min_length=1, max_length=20)
    transitions: list[InteractionTransition] = Field(min_length=1, max_length=40)
    keyboard: list[str] = Field(min_length=1, max_length=20)
    focus_management: list[str] = Field(min_length=1, max_length=20)
    touch: list[str] = Field(min_length=1, max_length=20)
    semantic_control: Code
    screen_reader_feedback: list[str] = Field(min_length=1, max_length=20)
    empty_error_loading: list[str] = Field(default_factory=list, max_length=20)
    journey_role: Code

    model_config = {"extra": "forbid", "str_strip_whitespace": True, "allow_inf_nan": False}

    @model_validator(mode="after")
    def state_edges_are_valid(self):
        states = set(self.states)
        if any(t.from_state not in states or t.to_state not in states for t in self.transitions):
            raise ValueError("Interaction transitions must reference declared states")
        return self


class SpatialAttributes(Contract):
    use_case: Literal[
        "product_visualisation", "product_exploration", "demonstration", "spatial_storytelling",
        "architecture", "interior", "education", "science", "brand_experience", "editorial",
        "data_explanation",
    ]
    presentation: Literal[
        "static_scene", "rotatable_view", "controlled_camera", "interactive_exploration",
        "layered_depth", "spatial_transition", "scroll_narrative", "configuration", "environment",
    ]
    communication_value: str = Field(min_length=1, max_length=1200)
    two_d_alternative: str = Field(min_length=1, max_length=1000)
    use_3d_when: list[str] = Field(min_length=1, max_length=20)
    prefer_2d_when: list[str] = Field(min_length=1, max_length=20)
    asset_size_kb: Annotated[int | None, Field(ge=0, le=500000)] = None
    model_complexity: Literal["unknown", "low", "medium", "high"] = "unknown"
    loading_strategy: list[str] = Field(min_length=1, max_length=20)
    fallback: str = Field(min_length=1, max_length=1000)
    keyboard_controls: list[str] = Field(min_length=1, max_length=20)
    text_equivalent: str = Field(min_length=1, max_length=1000)
    reduced_motion_alternative: str = Field(min_length=1, max_length=1000)
    render_cost: Literal["unknown", "low", "medium", "high"] = "unknown"
    maintenance_cost: Literal["unknown", "low", "medium", "high"] = "unknown"

    model_config = {"extra": "forbid", "str_strip_whitespace": True, "allow_inf_nan": False}


class MotionPayload(VisualPayload):
    domain: Literal[Domain.MOTION] = Domain.MOTION
    kind: Literal["technique"] = "technique"
    attributes: MotionAttributes


class InteractionPayload(VisualPayload):
    domain: Literal[Domain.INTERACTION] = Domain.INTERACTION
    kind: Literal["pattern"] = "pattern"
    attributes: InteractionAttributes


class SpatialPayload(VisualPayload):
    domain: Literal[Domain.SPATIAL_STORYTELLING] = Domain.SPATIAL_STORYTELLING
    kind: Literal["pattern"] = "pattern"
    attributes: SpatialAttributes


class ExperienceBeat(Contract):
    order: Annotated[int, Field(ge=0, le=100)]
    phase: Literal["opening", "attention", "discovery", "progression", "interaction", "conversion", "completion"]
    intent: str = Field(min_length=1, max_length=800)
    motion_intensity: Literal["still", "subtle", "moderate", "high"] = "still"
    interaction: RecordId | None = None
    spatial: RecordId | None = None
    stillness_reason: str | None = Field(default=None, max_length=500)


class CompositionAttributes(Contract):
    beats: list[ExperienceBeat] = Field(min_length=2, max_length=20)
    pacing: list[str] = Field(min_length=1, max_length=20)
    hierarchy: list[str] = Field(min_length=1, max_length=20)
    conflicts: list[str] = Field(default_factory=list, max_length=30)
    reduced_motion_sequence: list[str] = Field(min_length=2, max_length=20)

    model_config = {"extra": "forbid", "str_strip_whitespace": True, "allow_inf_nan": False}

    @model_validator(mode="after")
    def ordered_and_bounded(self):
        orders = [beat.order for beat in self.beats]
        if orders != sorted(set(orders)):
            raise ValueError("Experience beats must have unique ascending order")
        if sum(beat.motion_intensity == "high" for beat in self.beats) > max(1, len(self.beats) // 3):
            raise ValueError("High intensity motion is excessive for this composition")
        return self


class CompositionPayload(VisualPayload):
    domain: Literal[Domain.EXPERIENCE_COMPOSITION] = Domain.EXPERIENCE_COMPOSITION
    kind: Literal["composition"] = "composition"
    attributes: CompositionAttributes

    def references(self):
        refs = []
        for beat in self.attributes.beats:
            if beat.interaction:
                refs.append((beat.interaction, Domain.INTERACTION))
            if beat.spatial:
                refs.append((beat.spatial, Domain.SPATIAL_STORYTELLING))
        return refs


for _domain, _kind, _schema in (
    (Domain.MOTION, "technique", MotionPayload),
    (Domain.INTERACTION, "pattern", InteractionPayload),
    (Domain.SPATIAL_STORYTELLING, "pattern", SpatialPayload),
    (Domain.EXPERIENCE_COMPOSITION, "composition", CompositionPayload),
):
    register(_domain, _kind, _schema)


class M20Request(VisualRequest):
    schema_version: Literal["m20_request.v1"] = "m20_request.v1"
    context: Context
    reduced_motion: bool = False
    target_device: Literal["desktop", "tablet", "mobile", "unknown"] = "unknown"
    page_type: Code | None = None
    interaction_needs: list[Code] = Field(default_factory=list, max_length=20)
    performance_budget: Literal["unknown", "constrained", "standard", "generous"] = "unknown"


class M20Recommendation(Contract):
    schema_version: Literal["m20_recommendation.v1"] = "m20_recommendation.v1"
    domain: Domain
    status: Literal["recommended", "insufficient_approved_knowledge", "no_eligible_candidates",
                    "insufficient_request_context", "policy_restricted", "capability_limited"]
    selected: Candidate | None = None
    alternatives: list[Candidate] = Field(default_factory=list)
    approach: Literal["use_3d", "prefer_2d", "recommend_interaction", "recommend_motion", "compose"]
    reasons: list[str] = Field(min_length=1)
    accessibility: list[str] = Field(default_factory=list)
    performance: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def status_matches_candidate(self):
        if (self.status == "recommended") != (self.selected is not None):
            raise ValueError("Only recommended results can select knowledge")
        if self.status != "recommended" and self.alternatives:
            raise ValueError("Incomplete results cannot include alternatives")
        return self

