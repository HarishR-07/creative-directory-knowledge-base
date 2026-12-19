"""Semantic components and interaction patterns with explicit state requirements."""
from typing import Literal

from pydantic import Field, model_validator

from app.visual_intelligence.contracts import (
    Code, Contract, Domain, DomainDecision, RecordId, Text, VisualPayload, VisualRequest, register,
)
from app.visual_intelligence.layout import Family

ComponentType = Literal["navigation", "button", "call-to-action", "card", "form", "input", "hero",
    "testimonial", "pricing", "feature", "gallery", "product", "content", "data", "footer", "modal", "overlay"]
State = Literal["default", "hover", "focus", "active", "disabled", "loading", "error", "success", "open", "closed"]


class Slot(Contract):
    name: Code
    required: bool
    purpose: Text


class ComponentAttributes(Contract):
    component_type: ComponentType
    semantic_purpose: Text
    treatment: Literal["plain", "outlined", "filled", "elevated", "media", "mixed"]
    slots: list[Slot] = Field(min_length=1)
    allowed_layouts: list[Family] = Field(default_factory=list)
    colour_roles: list[Code] = Field(default_factory=list)
    typography_roles: list[Code] = Field(default_factory=list)
    spacing_tokens: list[Code] = Field(default_factory=list)
    responsive_rules: list[Text] = Field(min_length=1)
    accessibility: list[Text] = Field(min_length=1)
    interaction_id: RecordId | None = None

    @model_validator(mode="after")
    def unique(self):
        if len({s.name for s in self.slots}) != len(self.slots):
            raise ValueError("Duplicate component slots")
        if self.component_type in {"navigation", "button", "call-to-action", "form", "input", "modal", "overlay"} and not self.interaction_id:
            raise ValueError("Interactive components require an interaction reference")
        return self


class Component(VisualPayload):
    domain: Literal[Domain.COMPONENT] = Domain.COMPONENT
    kind: Literal["component"] = "component"
    attributes: ComponentAttributes

    def references(self):
        return [(self.attributes.interaction_id, Domain.INTERFACE)] if self.attributes.interaction_id else []

    def validate_link(self, target):
        super().validate_link(target)
        if isinstance(target, Interface):
            a = target.attributes
            if self.attributes.component_type in {"modal", "overlay"} and not (
                a.focus_trap and a.escape_closes and a.restores_focus):
                raise ValueError("Modal and overlay interactions require focus management")
            if self.attributes.component_type in {"button", "call-to-action", "navigation", "form", "input"} and not (
                a.focus_visible and a.keyboard):
                raise ValueError("Interactive components require keyboard and focus guidance")


class Transition(Contract):
    origin: State
    event: Code
    target: State


class InteractionAttributes(Contract):
    states: list[State] = Field(min_length=1)
    transitions: list[Transition] = Field(default_factory=list)
    keyboard: list[Text] = Field(default_factory=list)
    focus_visible: bool = False
    focus_trap: bool = False
    escape_closes: bool = False
    restores_focus: bool = False
    announces_errors: bool = False
    capabilities: list[Code] = Field(default_factory=list)

    @model_validator(mode="after")
    def valid(self):
        states = set(self.states)
        if len(states) != len(self.states) or "default" not in states:
            raise ValueError("Interaction requires unique states including default")
        if any(t.origin not in states or t.target not in states for t in self.transitions):
            raise ValueError("Transition references an unknown state")
        if len({(t.origin, t.event) for t in self.transitions}) != len(self.transitions):
            raise ValueError("Ambiguous transition")
        if "error" in states and not self.announces_errors:
            raise ValueError("Error states require an announcement strategy")
        return self


class Interface(VisualPayload):
    domain: Literal[Domain.INTERFACE] = Domain.INTERFACE
    kind: Literal["interaction"] = "interaction"
    attributes: InteractionAttributes

    def required_capabilities(self):
        return super().required_capabilities() | set(self.attributes.capabilities)


class ComponentRequest(VisualRequest):
    component_type: ComponentType | None = None
    layout_id: RecordId | None = None


class ComponentResult(Contract):
    schema_version: Literal["component_selection.v1"] = "component_selection.v1"
    decision: DomainDecision
    limitations: list[str]


def component_selection(db, request: ComponentRequest):
    from app.visual_intelligence.catalogue import approved_snapshot, parse_record
    from app.visual_intelligence.service import recommend
    layout = None
    if request.layout_id:
        row = approved_snapshot(db, [Domain.LAYOUT]).get(request.layout_id)
        if not row:
            return ComponentResult(decision=DomainDecision(domain=Domain.COMPONENT,
                status="no_eligible_candidates", reasons=["The requested layout is not approved."]),
                limitations=["No component was selected."])
        layout = parse_record(row)
        if layout.kind != "layout":
            raise ValueError("Expected a typed layout")
    def fits(payload):
        attrs = payload.attributes
        if request.component_type and attrs.component_type != request.component_type:
            return False
        if layout and attrs.allowed_layouts and layout.attributes.family not in attrs.allowed_layouts:
            return False
        return True
    decision = recommend(db, Domain.COMPONENT, request, kind="component", predicate=fits)
    return ComponentResult(decision=decision, limitations=[
        "Patterns specify semantic and interaction requirements. Verify rendered keyboard and focus behavior."])


for domain, kind, schema in ((Domain.COMPONENT, "component", Component),
                             (Domain.INTERFACE, "interaction", Interface)):
    register(domain, kind, schema)
