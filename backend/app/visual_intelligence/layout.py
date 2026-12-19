"""Typed layout families, composition, spacing and hierarchy."""
from typing import Annotated, Literal

from pydantic import Field, model_validator

from app.visual_intelligence.contracts import (
    Code, Contract, Domain, DomainDecision, RecordId, Text, VisualPayload, register,
)

Width = Annotated[int, Field(strict=True, ge=0, le=10000)]
PositivePx = Annotated[float, Field(gt=0, le=10000)]
Family = Literal["grid", "editorial", "asymmetric", "modular", "split", "cards", "minimal",
                 "dense", "visual-first", "content-first"]


class Placement(Contract):
    slot: Code
    span: Annotated[int, Field(strict=True, ge=1, le=24)]


class LayoutStep(Contract):
    min_width: Width
    columns: Annotated[int, Field(strict=True, ge=1, le=24)]
    gap_px: Annotated[float, Field(ge=0, le=256)]
    max_width_px: PositivePx | None = None
    navigation: Literal["expanded", "collapsed", "stacked"]
    image_placement: Literal["above", "beside", "below", "background", "none"]
    placements: list[Placement] = Field(min_length=1)
    reading_order: list[Code] = Field(min_length=1)

    @model_validator(mode="after")
    def grid(self):
        slots = [p.slot for p in self.placements]
        if len(set(slots)) != len(slots) or len(set(self.reading_order)) != len(self.reading_order):
            raise ValueError("Duplicate slots")
        if set(slots) != set(self.reading_order) or any(p.span > self.columns for p in self.placements):
            raise ValueError("Invalid slot span or reading order")
        return self


class LayoutAttributes(Contract):
    family: Family
    slots: list[Code] = Field(min_length=1)
    steps: list[LayoutStep] = Field(min_length=1, max_length=12)
    composition_id: RecordId | None = None
    spacing_id: RecordId | None = None
    hierarchy_id: RecordId | None = None
    guidance: list[Text] = Field(min_length=1)

    @model_validator(mode="after")
    def transitions(self):
        widths = [s.min_width for s in self.steps]
        if widths[0] != 0 or widths != sorted(set(widths)) or len(set(self.slots)) != len(self.slots):
            raise ValueError("Breakpoints must start at zero and increase; slots must be unique")
        if any(set(s.reading_order) != set(self.slots) for s in self.steps):
            raise ValueError("Every breakpoint must preserve all slots")
        if any(s.reading_order != self.steps[0].reading_order for s in self.steps):
            raise ValueError("Responsive visual changes must preserve logical reading order")
        return self


class Layout(VisualPayload):
    domain: Literal[Domain.LAYOUT] = Domain.LAYOUT
    kind: Literal["layout"] = "layout"
    attributes: LayoutAttributes

    def references(self):
        return [(ref, domain) for ref, domain in (
            (self.attributes.composition_id, Domain.COMPOSITION), (self.attributes.spacing_id, Domain.SPACING),
            (self.attributes.hierarchy_id, Domain.HIERARCHY)) if ref]

    def required_capabilities(self):
        required = super().required_capabilities()
        if any(s.columns > 1 for s in self.attributes.steps):
            required.add("grid-layout")
        if len(self.attributes.steps) > 1:
            required.add("responsive-layout")
        if any(s.navigation == "collapsed" for s in self.attributes.steps):
            required.add("collapsible-navigation")
        return required


def layout_at(layout: Layout, width: int) -> LayoutStep:
    if width < 0:
        raise ValueError("Viewport width must be nonnegative")
    return next(s for s in reversed(layout.attributes.steps) if s.min_width <= width)


class CompositionAttributes(Contract):
    alignment: Literal["start", "center", "end", "mixed", "baseline"]
    balance: Literal["symmetrical", "asymmetrical", "radial", "mixed"]
    grouping: list[Code] = Field(min_length=1)
    focal_priority: list[Code] = Field(min_length=1)
    rhythm: Literal["regular", "alternating", "progressive", "varied"]
    guidance: list[Text] = Field(min_length=1)


class Composition(VisualPayload):
    domain: Literal[Domain.COMPOSITION] = Domain.COMPOSITION
    kind: Literal["composition"] = "composition"
    attributes: CompositionAttributes


class SpaceToken(Contract):
    name: Code
    px: Annotated[float, Field(ge=0, le=512)]


class SpacingAttributes(Contract):
    tokens: list[SpaceToken] = Field(min_length=2)
    content_measure_ch: Annotated[float, Field(ge=20, le=120)]

    @model_validator(mode="after")
    def ordered(self):
        if len({t.name for t in self.tokens}) != len(self.tokens):
            raise ValueError("Duplicate spacing token")
        values = [t.px for t in self.tokens]
        if values != sorted(set(values)):
            raise ValueError("Spacing values must increase")
        return self


class Spacing(VisualPayload):
    domain: Literal[Domain.SPACING] = Domain.SPACING
    kind: Literal["spacing"] = "spacing"
    attributes: SpacingAttributes


class HierarchyAttributes(Contract):
    priority: list[Code] = Field(min_length=1)
    primary_action: Code | None = None
    guidance: list[Text] = Field(min_length=1)

    @model_validator(mode="after")
    def unique(self):
        if len(set(self.priority)) != len(self.priority) or (
            self.primary_action and self.primary_action not in self.priority):
            raise ValueError("Hierarchy requires unique priorities and a referenced action")
        return self


class Hierarchy(VisualPayload):
    domain: Literal[Domain.HIERARCHY] = Domain.HIERARCHY
    kind: Literal["hierarchy"] = "hierarchy"
    attributes: HierarchyAttributes


class LayoutResult(Contract):
    schema_version: Literal["layout_system.v1"] = "layout_system.v1"
    decision: DomainDecision
    limitations: list[str]


def layout_system(db, request):
    from app.visual_intelligence.service import recommend
    return LayoutResult(decision=recommend(db, Domain.LAYOUT, request, kind="layout"),
        limitations=["Grid spans describe placement. Verify actual content fit and keyboard order in the engine."])


for domain, kind, schema in ((Domain.LAYOUT, "layout", Layout), (Domain.COMPOSITION, "composition", Composition),
    (Domain.SPACING, "spacing", Spacing), (Domain.HIERARCHY, "hierarchy", Hierarchy)):
    register(domain, kind, schema)
