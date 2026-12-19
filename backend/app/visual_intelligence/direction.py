"""Bounded cross-domain coordination and an opt-in Creative Engine boundary."""
from hashlib import sha256
from itertools import product
import json
from typing import Annotated, Literal

from pydantic import Field, model_validator

from app.creative_engine.typography import request_typography
from app.creative_engine.typography_contracts import EngineTypographyRequest, EngineTypographyResponse
from app.visual_intelligence.catalogue import retrieve
from app.visual_intelligence.colour import contrast_checks
from app.visual_intelligence.components import ComponentType
from app.visual_intelligence.contracts import (
    Candidate, CapabilitySet, Code, Context, Contract, Domain, DomainDecision, RecordId, Status, Text,
    VisualPayload, VisualRequest, register,
)
from app.visual_intelligence.service import normalize, recommend


class DirectionAttributes(Contract):
    personality: list[Code] = Field(min_length=1)
    palette_id: RecordId
    layout_id: RecordId
    art_direction_id: RecordId
    component_ids: list[RecordId] = Field(min_length=1, max_length=12)
    tradeoffs: list[Text] = Field(min_length=1)

    @model_validator(mode="after")
    def unique(self):
        if len(set(self.component_ids)) != len(self.component_ids):
            raise ValueError("Duplicate component references")
        return self


class DirectionKnowledge(VisualPayload):
    domain: Literal[Domain.DIRECTION] = Domain.DIRECTION
    kind: Literal["direction"] = "direction"
    attributes: DirectionAttributes

    def references(self):
        a = self.attributes
        return [(a.palette_id, Domain.COLOUR_PALETTE), (a.layout_id, Domain.LAYOUT),
            (a.art_direction_id, Domain.ART_DIRECTION), *((i, Domain.COMPONENT) for i in a.component_ids)]


register(Domain.DIRECTION, "direction", DirectionKnowledge)


class DirectionRequest(Contract):
    schema_version: Literal["visual_direction_request.v1"] = "visual_direction_request.v1"
    context: Context
    primary_conversion: Text | None = None
    content_density: Literal["low", "medium", "high"] | None = None
    product_complexity: Literal["low", "medium", "high"] | None = None
    existing_colours: list[Annotated[str, Field(pattern=r"^#[0-9A-Fa-f]{6}$")]] = Field(default_factory=list)
    forbidden_colours: list[Annotated[str, Field(pattern=r"^#[0-9A-Fa-f]{6}$")]] = Field(default_factory=list)
    theme: Literal["light", "dark"] = "light"
    component_types: list[ComponentType] = Field(default_factory=list, max_length=4)
    asset_permissions: list[Code] = Field(default_factory=list)
    capabilities: CapabilitySet = Field(default_factory=CapabilitySet)
    typography: EngineTypographyRequest | None = None
    limit: Annotated[int, Field(strict=True, ge=1, le=3)] = 2

    @model_validator(mode="after")
    def unique(self):
        if len(set(self.component_types)) != len(self.component_types):
            raise ValueError("Duplicate component types")
        return self


class ConsistencyCheck(Contract):
    rule: str
    state: Literal["pass", "conflict", "unknown"]
    basis: Literal["objective", "heuristic", "human_review"]
    explanation: str


class RankDimension(Contract):
    dimension: Literal["context", "coherence", "evidence", "feasibility", "accessibility", "performance", "brand"]
    points: float
    maximum: float
    explanation: str


class VisualDirection(Contract):
    id: str
    name: str
    personality: list[str]
    context: Context
    palette: Candidate
    typography: EngineTypographyResponse
    layout: Candidate
    composition: Candidate | None = None
    spacing: Candidate | None = None
    hierarchy: Candidate | None = None
    art_direction: Candidate
    image: Candidate | None = None
    components: list[Candidate]
    template: Candidate | None = None
    checks: list[ConsistencyCheck]
    ranking: list[RankDimension]
    tradeoffs: list[str]
    limitations: list[str]


class DirectionResult(Contract):
    schema_version: Literal["visual_direction_result.v1"] = "visual_direction_result.v1"
    status: Status
    capability_state: Literal["supported_now", "supported_with_limitations", "requires_new_capability",
                              "research_only", "unsuitable"] = "supported_with_limitations"
    selected: VisualDirection | None = None
    alternatives: list[VisualDirection] = Field(default_factory=list)
    domains: dict[str, DomainDecision] = Field(default_factory=dict)
    typography_status: str | None = None
    conflicts: list[str] = Field(default_factory=list)
    missing: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def consistent(self):
        if (self.status == "recommended") != (self.selected is not None):
            raise ValueError("Only complete recommendations may select a direction")
        if not self.selected and self.alternatives:
            raise ValueError("Incomplete results cannot contain alternatives")
        if self.status == "capability_limited":
            self.capability_state = "requires_new_capability"
        return self


def consistency(request, palette, layout, art, components, typography, linked, image=None):
    checks = []
    def add(rule, state, basis, explanation):
        checks.append(ConsistencyCheck(rule=rule, state=state, basis=basis, explanation=explanation))
    themes = palette.payload.attributes.themes
    theme = next((t for t in themes if t.mode == request.theme), None)
    add("theme", "pass" if theme else "conflict", "objective", "Requested theme must exist.")
    if theme:
        contrast = [c for c in contrast_checks(palette.payload) if c["theme"] == request.theme
                    and c["use"] == "normal_text" and not c["disabled_exemption_review"]]
        add("text-contrast", "pass" if contrast and all(c["passes"] for c in contrast) else "conflict",
            "objective", "Declared text pairs in the requested theme meet the threshold.")
        swatches = {s.value.upper() for s in palette.payload.attributes.swatches}
        if request.existing_colours:
            add("brand-colours", "pass" if set(c.upper() for c in request.existing_colours) <= swatches else "conflict",
                "objective", "Supplied identity colours must be retained in the palette.")
        if request.forbidden_colours:
            add("forbidden-colours", "conflict" if swatches & {c.upper() for c in request.forbidden_colours}
                else "pass", "objective", "Palette must exclude explicitly forbidden colours.")
    a = art.payload.attributes
    add("art-palette", "unknown" if not a.palette_id else "pass" if a.palette_id == palette.record_id else "conflict",
        "objective", "Art direction must reference the selected palette when specified.")
    add("art-layout", "unknown" if not a.layout_id else "pass" if a.layout_id == layout.record_id else "conflict",
        "objective", "Art direction must reference the selected layout when specified.")
    for component in components:
        allowed = component.payload.attributes.allowed_layouts
        add("component-layout", "unknown" if not allowed else
            "pass" if layout.payload.attributes.family in allowed else "conflict", "objective",
            "Component layout families must match the selected layout.")
        roles = set(component.payload.attributes.colour_roles)
        available = set(theme.roles) if theme else set()
        add("component-colour", "pass" if roles <= available else "conflict", "objective",
            "Component colour roles must exist in the selected theme.")
        type_roles = set(component.payload.attributes.typography_roles)
        actual_roles = {r.key for r in typography.decision.system.roles} if typography.decision.system else set()
        add("component-type", "pass" if type_roles <= actual_roles else "conflict", "objective",
            "Component typography roles must exist in the M18 system.")
        interaction_id = component.payload.attributes.interaction_id
        interaction = linked.get(interaction_id)
        if interaction:
            required = interaction.required_capabilities()
            add("interaction-capabilities", "pass" if required <= set(request.capabilities.supported) else "conflict",
                "objective", "Interaction requirements must fit the engine capabilities.")
        spacing = linked.get(layout.payload.attributes.spacing_id)
        tokens = set(component.payload.attributes.spacing_tokens)
        if tokens:
            add("component-spacing", "unknown" if not spacing else
                "pass" if tokens <= {t.name for t in spacing.attributes.tokens} else "conflict",
                "objective", "Spacing tokens must exist when the layout references a spacing scale.")
    if image:
        add("image-category", "pass" if image.payload.attributes.category in a.categories else "conflict",
            "objective", "Selected image category must match the art direction.")
    add("typography", "pass" if typography.status == "recommended" else "conflict",
        "objective", "Typography must pass M18 eligibility and capability checks.")
    add("visual-coherence", "unknown", "human_review",
        "Review visual balance, personality and actual rendered readability.")
    return checks


def recommend_direction(db, request: DirectionRequest) -> DirectionResult:
    ctx = request.context
    if not ctx.business_category or not ctx.business_description or not ctx.purpose or not ctx.audience or not request.primary_conversion:
        return DirectionResult(status="insufficient_request_context", missing=[
            "Business category, description, purpose, audience and primary conversion are required."])
    if request.typography is None:
        return DirectionResult(status="insufficient_request_context", missing=["M18 typography request and capabilities"])
    if ctx.restrictions:
        return DirectionResult(status="policy_restricted",
            conflicts=["Free-text restrictions require review and structured constraints before recommendation."])
    for field in ("primary_conversion", "content_density", "product_complexity"):
        if getattr(ctx, field) and getattr(request, field) and getattr(ctx, field) != getattr(request, field):
            return DirectionResult(status="policy_restricted", conflicts=["Conflicting context: " + field])
    required_caps = {"colour-tokens", "art-direction", "component-patterns"}
    if not required_caps <= set(request.capabilities.supported):
        return DirectionResult(status="capability_limited",
            missing=["Unsupported capability: " + c for c in sorted(required_caps - set(request.capabilities.supported))])
    typography_request = request.typography.model_copy(deep=True)
    tc = typography_request.context
    for field, value in (("organization_type", ctx.business_category), ("website_purpose", ctx.purpose),
                         ("audience", ctx.audience), ("brand_personality", ctx.personality)):
        old = getattr(tc, field)
        if old and value and old != value:
            return DirectionResult(status="policy_restricted", conflicts=["Conflicting typography context: " + field])
        if not old:
            setattr(tc, field, value)
    typography = request_typography(db, typography_request)
    domains = [Domain.COLOUR_PALETTE, Domain.LAYOUT, Domain.ART_DIRECTION, Domain.COMPONENT, Domain.DIRECTION,
               Domain.IMAGERY, Domain.INTERFACE, Domain.SPACING, Domain.COMPOSITION, Domain.HIERARCHY]
    rows = retrieve(db, domains)
    linked = {rid: payload for rid, payload, _ in rows}
    linked_candidates = {rid: Candidate(record_id=rid, payload=payload, evidence=evidence, score=[],
        limitations=list(payload.provenance.limitations)) for rid, payload, evidence in rows}
    selection_context = ctx.model_copy(update={field: getattr(request, field) or getattr(ctx, field)
        for field in ("primary_conversion", "content_density", "product_complexity")})
    base = VisualRequest(context=selection_context, capabilities=request.capabilities, limit=3)
    decisions = {}
    for domain, kind in ((Domain.COLOUR_PALETTE, "palette"), (Domain.LAYOUT, "layout"),
                         (Domain.ART_DIRECTION, "art-direction"), (Domain.COMPONENT, "component")):
        decisions[domain.value] = recommend(db, domain, base, kind=kind, catalogue_rows=rows)
    missing = [name for name, d in decisions.items() if d.status != "recommended"]
    if typography.status != "recommended":
        missing.append("typography")
    if missing:
        statuses = [decisions[n].status for n in missing if n in decisions]
        if typography.status != "recommended":
            statuses.append(typography.status.value)
        status = ("capability_limited" if "capability_limited" in statuses or
                  typography.capability_state == "requires_new_capability" else
                  "policy_restricted" if "policy_restricted" in statuses else
                  "insufficient_approved_knowledge" if "insufficient_approved_knowledge" in statuses else
                  "no_eligible_candidates")
        return DirectionResult(status=status, domains=decisions, typography_status=typography.status.value, missing=missing)
    images = [None]
    if request.asset_permissions:
        image_request = base.model_copy(update={"required_permissions": request.asset_permissions})
        image_decision = recommend(db, Domain.IMAGERY, image_request, kind="image", catalogue_rows=rows,
            predicate=lambda p: p.attributes.asset is not None)
        decisions[Domain.IMAGERY.value] = image_decision
        if not image_decision.selected:
            return DirectionResult(status=image_decision.status, domains=decisions,
                typography_status=typography.status.value, missing=["licensed imagery"])
        images = [image_decision.selected, *image_decision.alternatives][:2]
    def choices(domain):
        d = decisions[domain.value]
        return [d.selected, *d.alternatives]
    component_choices = choices(Domain.COMPONENT)
    if request.component_types:
        # Select a bounded set of distinct semantic types for the requested brief.
        groups = []
        for kind in request.component_types:
            decision = recommend(db, Domain.COMPONENT, base, kind="component", catalogue_rows=rows,
                                 predicate=lambda p, k=kind: p.attributes.component_type == k)
            if not decision.selected:
                return DirectionResult(status=decision.status, domains=decisions,
                    typography_status=typography.status.value, missing=["component:" + kind])
            groups.append([decision.selected, *decision.alternatives][:2])
        component_sets = list(product(*groups))
    else:
        component_sets = [(c,) for c in component_choices]
    directions, conflicts = [], set()
    template_decision = recommend(db, Domain.DIRECTION, base, kind="direction", catalogue_rows=rows)
    templates = [(c.record_id, c.payload, c.evidence) for c in
        ([template_decision.selected, *template_decision.alternatives] if template_decision.selected else [])]
    for palette, layout, art, components, image in product(choices(Domain.COLOUR_PALETTE), choices(Domain.LAYOUT),
                                                    choices(Domain.ART_DIRECTION), component_sets, images):
        checks = consistency(request, palette, layout, art, components, typography, linked, image)
        failures = [c.rule + ": " + c.explanation for c in checks if c.state == "conflict"]
        if failures:
            conflicts.update(failures)
            continue
        template = None
        for rid, payload, evidence in templates:
            a = payload.attributes
            if (a.palette_id == palette.record_id and a.layout_id == layout.record_id and
                a.art_direction_id == art.record_id and set(a.component_ids) == {c.record_id for c in components}):
                template = Candidate(record_id=rid, payload=payload, evidence=evidence, score=[], limitations=[])
                break
        candidates = [palette, layout, art, *components]
        matches = sum(len(p.matched) for c in candidates for p in c.score)
        # Equal-weight dimensions order candidates, with unknown performance left unscored.
        ranking = [
            RankDimension(dimension="context", points=min(matches, 10), maximum=10, explanation="Structured context matches, capped at ten."),
            RankDimension(dimension="coherence", points=1, maximum=1, explanation="All hard consistency checks passed."),
            RankDimension(dimension="evidence", points=1 if all(c.evidence for c in candidates) else 0,
                          maximum=1, explanation="Every selected record retains evidence."),
            RankDimension(dimension="feasibility", points=1, maximum=1, explanation="Declared capabilities passed."),
            RankDimension(dimension="accessibility", points=1, maximum=1, explanation="Declared text pairs passed; rendering remains unverified."),
            RankDimension(dimension="performance", points=0, maximum=1, explanation="No measured page performance available."),
            RankDimension(dimension="brand", points=1 if template else 0, maximum=1,
                          explanation="A matching approved direction provides contextual support when present."),
        ]
        ids = [palette.record_id, layout.record_id, art.record_id, *(c.record_id for c in components),
               image.record_id if image else None]
        identity = sha256(json.dumps([ids, typography.decision.system.system_id, request.theme]).encode()).hexdigest()
        directions.append(VisualDirection(id=identity, name=palette.payload.name + " / " + layout.payload.name,
            personality=ctx.personality, context=selection_context, palette=palette, typography=typography, layout=layout,
            composition=linked_candidates.get(layout.payload.attributes.composition_id),
            spacing=linked_candidates.get(layout.payload.attributes.spacing_id),
            hierarchy=linked_candidates.get(layout.payload.attributes.hierarchy_id),
            art_direction=art, image=image, components=list(components), template=template, checks=checks, ranking=ranking,
            tradeoffs=["Visual coherence and rendered behavior require human review."],
            limitations=["Performance is unmeasured. Asset delivery is outside this direction."]))
    if not directions:
        return DirectionResult(status="no_eligible_candidates", domains=decisions,
            typography_status=typography.status.value, conflicts=sorted(conflicts))
    directions.sort(key=lambda d: (-sum(s.points for s in d.ranking), d.id))
    return DirectionResult(status="recommended", selected=directions[0], alternatives=directions[1:request.limit],
        domains=decisions, typography_status=typography.status.value, conflicts=sorted(conflicts))
