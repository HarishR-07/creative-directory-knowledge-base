from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator
from app.creative_engine.strategy import StrategySignal
from app.creative_engine.typography_contracts import EngineTypographyRequest, EngineTypographyResponse
from app.visual_intelligence.direction import DirectionRequest, DirectionResult


class ExistingVisualIdentity(BaseModel):
    model_config = ConfigDict(extra="forbid")

    logo_reference: str | None = Field(default=None, max_length=1000)
    colors: list[str] = Field(default_factory=list, max_length=20)
    notes: str | None = Field(default=None, max_length=4000)

    @field_validator("colors")
    @classmethod
    def validate_hex_colors(cls, colors: list[str]) -> list[str]:
        if any(len(color) != 7 or not color.startswith("#") or any(char not in "0123456789abcdefABCDEF" for char in color[1:]) for color in colors):
            raise ValueError("Colors must use #RRGGBB hex notation")
        return colors


class BrandBrief(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=240)
    website_url: str | None = Field(default=None, max_length=2048)
    business_description: str = Field(min_length=1, max_length=8000)
    industry: str | None = Field(default=None, max_length=240)
    business_model: str | None = Field(default=None, max_length=500)
    products_services: list[str] = Field(default_factory=list, max_length=30)
    target_audience: list[str] = Field(default_factory=list, max_length=30)
    brand_personality: list[str] = Field(default_factory=list, max_length=20)
    market_positioning: str | None = Field(default=None, max_length=2000)
    differentiators: list[str] = Field(default_factory=list, max_length=30)
    objectives: list[str] = Field(default_factory=list, max_length=20)
    competitors: list[str] = Field(default_factory=list, max_length=20)
    desired_action: str | None = Field(default=None, max_length=1000)
    preferences: list[str] = Field(default_factory=list, max_length=30)
    restrictions: list[str] = Field(default_factory=list, max_length=30)
    existing_visual_identity: ExistingVisualIdentity = Field(default_factory=ExistingVisualIdentity)


class CreativeBriefRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["creative_brief.v1"] = "creative_brief.v1"
    brand: BrandBrief
    locale: str = Field(default="en", min_length=2, max_length=20)


class BrandClaim(BaseModel):
    model_config = ConfigDict(extra="forbid")

    field: str
    value: str | list[str]
    origin: Literal["user_provided", "source_supported", "system_inference", "unverified_assumption"]
    user_confirmed: bool = False
    evidence_ids: list[str] = Field(default_factory=list)
    confidence: Literal["high", "medium", "low", "unknown"] = "unknown"
    explanation: str = ""
    missing_information: list[str] = Field(default_factory=list)


class ProfileAttribute(BaseModel):
    model_config = ConfigDict(extra="forbid")

    attribute: str
    value: str | list[str] | dict | None
    provenance: Literal["user_provided", "source_supported", "system_inference", "unverified_assumption", "unknown"]
    evidence_ids: list[str] = Field(default_factory=list)
    confidence: Literal["high", "medium", "low", "unknown"]
    explanation: str
    missing_information: list[str] = Field(default_factory=list)


class DesignKnowledgeReference(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evidence_id: str
    knowledge_item_id: str | None = None
    title: str
    category: str
    summary: str
    evidence_classification: str | None = None
    source_locator: str | None = None
    source: dict | None = None
    retrieval_mode: str
    rank_score: float
    review_status: str | None = None
    relationship: Literal["directly_relevant_design_guidance", "contextual_support", "general_design_knowledge", "weak_or_insufficient_match"] = "general_design_knowledge"
    limitations: list[str] = Field(default_factory=list)
    retrieval_intents: list[str] = Field(default_factory=list)
    decision_relevance: list[dict] = Field(default_factory=list)
    relevance_reason: str | None = None


class BrandProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["brand_profile.v2"] = "brand_profile.v2"
    attributes: list[ProfileAttribute]
    design_knowledge: list[DesignKnowledgeReference] = Field(default_factory=list)
    missing_information: list[str]
    assumptions: list[str] = Field(default_factory=list)
    questions: list[str]
    limitations: list[str] = Field(default_factory=list)


class CreativeDecisionObject(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision_id: str
    category: Literal["concept", "perception", "visual", "color", "typography", "layout", "imagery", "ux", "motion", "accessibility", "technical"]
    recommendation: str
    reasoning: str
    decision_type: Literal["recommendation", "system_interpretation", "verified_technical_requirement", "hypothesis"] = "system_interpretation"
    related_profile_attributes: list[str] = Field(default_factory=list)
    related_attribute_provenance: dict[str, str] = Field(default_factory=dict)
    evidence_ids: list[str] = Field(default_factory=list)
    evidence_relationships: list[dict[str, str]] = Field(default_factory=list)
    confidence: Literal["high", "medium", "low", "unknown"]
    assumptions: list[str] = Field(default_factory=list)
    tradeoffs: list[str] = Field(default_factory=list)
    unresolved_information: list[str] = Field(default_factory=list)


class CreativeDirection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    direction_id: str
    name: str
    core_concept: str
    intended_perception: str
    visual_philosophy: str
    colour_strategy: str
    typography_strategy: str
    layout_principles: list[str]
    imagery_approach: str
    ux_interaction_philosophy: str
    motion_recommendations: list[str]
    accessibility_considerations: list[str]
    technical_feasibility: str
    decisions: list[CreativeDecisionObject]
    rationale: str
    assumptions: list[str]
    unresolved_questions: list[str]
    advantages: list[str]
    disadvantages: list[str]


class DirectionComparison(BaseModel):
    model_config = ConfigDict(extra="forbid")

    criteria: dict[str, dict[str, str]]
    recommendation_status: Literal["recommended", "needs_more_information"]
    recommended_direction_id: str | None
    recommendation_rationale: str
    knowledge_gaps: list[str]
    tradeoffs: dict[str, list[str]] = Field(default_factory=dict)


class CreativeDirectionsResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["creative_directions.v1"] = "creative_directions.v1"
    brand_profile: BrandProfile
    directions: list[CreativeDirection] = Field(min_length=2, max_length=3)
    comparison: DirectionComparison
    evidence: list[DesignKnowledgeReference]


class WebsiteBlueprintRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["website_blueprint_request.v1"] = "website_blueprint_request.v1"
    brand: BrandBrief
    brand_profile: BrandProfile | None = None
    available_directions: list[CreativeDirection] | None = Field(default=None, min_length=2, max_length=3)
    selected_direction_id: str | None = Field(default=None, max_length=100)
    preferences: list[str] = Field(default_factory=list, max_length=30)
    constraints: list[str] = Field(default_factory=list, max_length=30)
    additional_instructions: str | None = Field(default=None, max_length=4000)
    typography_intelligence: EngineTypographyRequest | None = None
    visual_intelligence: DirectionRequest | None = None


class BlueprintDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision_id: str
    recommendation: str
    rationale: str
    related_profile_attributes: list[str] = Field(default_factory=list)
    direction_id: str
    evidence_ids: list[str] = Field(default_factory=list)
    origin: Literal["user_provided", "knowledge_supported", "system_interpretation", "proposal", "unknown"]
    assumptions: list[str] = Field(default_factory=list)
    alternatives: list[str] = Field(default_factory=list)


class BlueprintColor(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    hex_value: str = Field(pattern=r"^#[0-9A-Fa-f]{6}$")
    role: Literal["primary", "secondary", "accent", "background", "surface", "heading_text", "body_text", "border", "success", "warning", "error"]
    provenance: Literal["user_provided", "proposal"]
    usage: str
    rationale: str
    contrast_checks: list[dict[str, str | float]] = Field(default_factory=list)


class BlueprintTypography(BaseModel):
    model_config = ConfigDict(extra="forbid")

    family: str
    role: str
    weight: str
    fallbacks: list[str]
    usage: str
    rationale: str
    licensing_status: str


class DesignSystemDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    recommendation: str
    rationale: str
    origin: Literal["user_provided", "system_inference", "approved_knowledge", "provisional"]
    confidence: Literal["high", "medium", "low", "unknown"]
    source_attributes: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    constraints_considered: list[str] = Field(default_factory=list)
    alternatives_considered: list[str] = Field(default_factory=list)


class DesignSystemColorToken(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    value: str = Field(pattern=r"^#[0-9A-Fa-f]{6}$")
    role: Literal["background", "surface", "body_text", "border", "accent"]
    origin: Literal["user_provided", "system_inference", "approved_knowledge", "provisional"]
    confidence: Literal["high", "medium", "low", "unknown"]
    rationale: str
    evidence_ids: list[str] = Field(default_factory=list)
    contrast_on_page: float = Field(ge=1, le=21)


class DesignSystemTypographyRole(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Literal["display", "body", "interface"]
    family: str
    weight: int = Field(ge=100, le=900)
    size_px: dict[str, int]
    line_height: float = Field(gt=0)
    fallbacks: list[str]
    licensing: str


class DesignSystemComponentPattern(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pattern: str
    selection: str
    behavior: str


class DesignSystemInteractionPattern(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pattern: str
    behavior: str


class DesignSystem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["design_system.v1"] = "design_system.v1"
    strategy_signals: dict[str, StrategySignal]
    strategy_unknowns: list[str]
    visual_unknowns: list[str]
    color_tokens: list[DesignSystemColorToken]
    typography_roles: list[DesignSystemTypographyRole]
    layout_tokens: dict
    component_patterns: list[DesignSystemComponentPattern]
    interaction_patterns: list[DesignSystemInteractionPattern]
    visual_asset_guidance: dict
    decisions: dict[str, DesignSystemDecision]
    validation: dict


class WebsiteBlueprintSection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    purpose: str
    user_problem: str
    key_message: str
    content_elements: list[str]
    composition: str
    visual_treatment: str
    imagery_requirements: list[str]
    interaction_behavior: list[str]
    actions: list[str]
    mobile_behavior: str
    accessibility_requirements: list[str]
    evidence_ids: list[str] = Field(default_factory=list)
    rationale: str
    assumptions: list[str] = Field(default_factory=list)
    decision_ids: list[str] = Field(default_factory=list)


class BlueprintPage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    slug: str
    purpose: str
    intended_audience: str
    primary_action: str
    secondary_actions: list[str]
    content_requirements: list[str]
    navigation_relationships: list[str]
    sections: list[WebsiteBlueprintSection] = Field(min_length=1, max_length=20)


class WebsiteBlueprint(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["website_blueprint.v1"] = "website_blueprint.v1"
    executive_summary: dict
    visual_strategy: dict
    color_system: list[BlueprintColor]
    typography_system: list[BlueprintTypography]
    design_system: DesignSystem
    pages: list[BlueprintPage] = Field(min_length=1, max_length=20)
    header_navigation: dict
    footer: dict
    ux_conversion_strategy: dict
    content_storytelling: dict
    imagery_visual_assets: dict
    motion_interaction_3d: dict
    responsive_behavior: dict
    accessibility_performance: dict
    technical_implementation: dict
    decisions: list[BlueprintDecision]
    completeness: dict


class BlueprintQualityAssessment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["evidence_backed", "provisional", "generic_fallback", "insufficient_knowledge"]
    decision_count: int
    directly_supported_count: int
    unsupported_decisions: list[str]
    limitations: list[str]


class WebsiteBlueprintResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["website_blueprint_response.v1"] = "website_blueprint_response.v1"
    brand_profile: BrandProfile
    selected_direction: CreativeDirection
    evidence: list[DesignKnowledgeReference]
    blueprint: WebsiteBlueprint
    typography_intelligence: EngineTypographyResponse | None = None
    visual_intelligence: DirectionResult | None = None
    quality_assessment: BlueprintQualityAssessment | None = None


class CreativeDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: str = Field(min_length=1, max_length=2000)
    rationale: str = Field(min_length=1, max_length=4000)
    evidence_ids: list[str] = Field(default_factory=list, max_length=30)
    origin: Literal["knowledge_supported", "interpretation", "assumption"]
    constraints_considered: list[str] = Field(default_factory=list, max_length=30)
    alternatives_or_avoid: list[str] = Field(default_factory=list, max_length=30)


class BlueprintSection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=200)
    purpose: str = Field(min_length=1, max_length=2000)
    content_direction: str = Field(min_length=1, max_length=4000)
    interactions: list[str] = Field(default_factory=list, max_length=20)
    responsive_notes: list[str] = Field(default_factory=list, max_length=20)
    accessibility_notes: list[str] = Field(default_factory=list, max_length=20)
    evidence_ids: list[str] = Field(default_factory=list, max_length=30)


class CreativeBlueprint(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["creative_blueprint.v1"] = "creative_blueprint.v1"
    executive_concept: str = Field(min_length=1, max_length=4000)
    brand_analysis: list[CreativeDecision] = Field(min_length=1, max_length=30)
    design_direction: list[CreativeDecision] = Field(min_length=1, max_length=30)
    color_system: list[CreativeDecision] = Field(min_length=1, max_length=20)
    typography: list[CreativeDecision] = Field(min_length=1, max_length=20)
    pages: list[str] = Field(min_length=1, max_length=30)
    navigation: CreativeDecision
    homepage_sections: list[BlueprintSection] = Field(min_length=1, max_length=30)
    inner_page_concepts: list[CreativeDecision] = Field(min_length=1, max_length=30)
    custom_sections: list[CreativeDecision] = Field(default_factory=list, max_length=30)
    ux_conversion: list[CreativeDecision] = Field(min_length=1, max_length=30)
    content_direction: list[CreativeDecision] = Field(min_length=1, max_length=30)
    imagery_direction: list[CreativeDecision] = Field(min_length=1, max_length=30)
    motion_interactions: list[CreativeDecision] = Field(default_factory=list, max_length=30)
    three_d_storytelling: list[CreativeDecision] = Field(default_factory=list, max_length=20)
    accessibility: list[str] = Field(min_length=1, max_length=40)
    responsive_behavior: list[str] = Field(min_length=1, max_length=40)
    technical_stack: list[CreativeDecision] = Field(min_length=1, max_length=30)
    performance: list[str] = Field(min_length=1, max_length=40)
    implementation_instructions: list[str] = Field(min_length=1, max_length=60)
    master_prompt: str = Field(min_length=1, max_length=30000)


def validate_blueprint_evidence(blueprint: CreativeBlueprint, evidence_ids: set[str]) -> CreativeBlueprint:
    for decision in (
        blueprint.brand_analysis + blueprint.design_direction + blueprint.color_system + blueprint.typography
        + [blueprint.navigation] + blueprint.inner_page_concepts + blueprint.custom_sections
        + blueprint.ux_conversion + blueprint.content_direction + blueprint.imagery_direction
        + blueprint.motion_interactions + blueprint.three_d_storytelling + blueprint.technical_stack
    ):
        unknown = set(decision.evidence_ids) - evidence_ids
        if unknown:
            raise ValueError("Blueprint references evidence outside the supplied evidence pack")
    for section in blueprint.homepage_sections:
        if set(section.evidence_ids) - evidence_ids:
            raise ValueError("Blueprint references evidence outside the supplied evidence pack")
    return blueprint
