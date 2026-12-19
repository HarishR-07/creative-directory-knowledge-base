"""Colour theory, semantic mappings and validated theme systems."""
from colorsys import rgb_to_hls
from typing import Annotated, Literal

from pydantic import Field, model_validator

from app.intelligence.colors import contrast_ratio
from app.visual_intelligence.contracts import (
    Code, Contract, Domain, DomainDecision, RecordId, Text, VisualPayload, register,
)

Hex = Annotated[str, Field(pattern=r"^#[0-9A-Fa-f]{6}$")]
Role = Literal["primary", "secondary", "accent", "neutral", "background", "surface",
               "text", "border", "success", "warning", "error", "informational"]
Relationship = Literal["monochromatic", "analogous", "complementary", "split-complementary",
                       "triadic", "tetradic", "achromatic", "custom"]
State = Literal["default", "hover", "focus", "active", "disabled", "error"]
ContrastUse = Literal["normal_text", "large_text", "control", "focus"]


def hsl(value):
    if len(value) != 7 or not value.startswith("#"):
        raise ValueError("Expected opaque sRGB hex")
    rgb = [int(value[i:i+2], 16) / 255 for i in (1, 3, 5)]
    hue, lightness, saturation = rgb_to_hls(*rgb)
    return {"hue": round(hue * 360, 4), "saturation": round(saturation, 4), "lightness": round(lightness, 4)}


class Swatch(Contract):
    id: Code
    value: Hex
    temperature: Literal["warm", "cool", "neutral", "unknown"] = "unknown"


class Pair(Contract):
    foreground: Role
    background: Role
    use: ContrastUse
    state: State = "default"


class Theme(Contract):
    mode: Literal["light", "dark"]
    roles: dict[Role, Code]
    states: dict[State, dict[Role, Code]] = Field(default_factory=dict)
    pairs: list[Pair] = Field(min_length=1)

    @model_validator(mode="after")
    def complete(self):
        if not {"background", "surface", "text", "primary", "secondary", "neutral", "border",
                "accent", "success", "warning", "error", "informational"} <= self.roles.keys():
            raise ValueError("Theme requires core semantic roles")
        if "default" in self.states:
            raise ValueError("Default state uses the theme roles")
        for pair in self.pairs:
            mapping = {**self.roles, **self.states.get(pair.state, {})}
            if pair.state != "default" and pair.state not in self.states:
                raise ValueError("Contrast pair references an unknown state")
            if pair.foreground not in mapping or pair.background not in mapping:
                raise ValueError("Contrast pair references an unknown role")
        if not any(p.foreground == "text" and p.background == "background" and p.use == "normal_text"
                   and p.state == "default" for p in self.pairs):
            raise ValueError("Theme requires a normal text on background check")
        if not any(p.foreground == "text" and p.background == "surface" and p.use == "normal_text"
                   and p.state == "default" for p in self.pairs):
            raise ValueError("Theme requires a normal text on surface check")
        return self


class PaletteAttributes(Contract):
    swatches: list[Swatch] = Field(min_length=2, max_length=100)
    relationship: Relationship
    themes: list[Theme] = Field(min_length=1, max_length=2)
    usage: list[Text] = Field(min_length=1)

    @model_validator(mode="after")
    def references(self):
        ids = {s.id for s in self.swatches}
        if len(ids) != len(self.swatches) or len({t.mode for t in self.themes}) != len(self.themes):
            raise ValueError("Duplicate swatch or theme")
        for theme in self.themes:
            if any(v not in ids for mapping in [theme.roles, *theme.states.values()] for v in mapping.values()):
                raise ValueError("Theme references an unknown swatch")
        return self


class Palette(VisualPayload):
    domain: Literal[Domain.COLOUR_PALETTE] = Domain.COLOUR_PALETTE
    kind: Literal["palette"] = "palette"
    attributes: PaletteAttributes

    def eligibility_issues(self):
        issues = []
        if any(not c["passes"] and not c["disabled_exemption_review"] for c in contrast_checks(self)):
            issues.append("A declared active contrast pair fails its required threshold.")
        if any(c["state"] == "fail" for c in relationship_checks(self)):
            issues.append("The declared colour relationship conflicts with the primary swatches.")
        return issues


class TheoryAttributes(Contract):
    relationship: Relationship
    emphasis: Literal["low", "medium", "high"]
    temperature: Literal["warm", "cool", "mixed", "neutral", "unknown"]
    guidance: list[Text] = Field(min_length=1)


class Theory(VisualPayload):
    domain: Literal[Domain.COLOUR] = Domain.COLOUR
    kind: Literal["theory"] = "theory"
    attributes: TheoryAttributes


class SemanticAttributes(Contract):
    palette_id: RecordId
    role_guidance: dict[Role, list[Text]]
    state_guidance: dict[State, list[Text]] = Field(default_factory=dict)

    @model_validator(mode="after")
    def populated(self):
        if not self.role_guidance or any(not v for v in self.role_guidance.values()):
            raise ValueError("Semantic guidance requires populated roles")
        return self


class Semantics(VisualPayload):
    domain: Literal[Domain.COLOUR_SEMANTICS] = Domain.COLOUR_SEMANTICS
    kind: Literal["semantics"] = "semantics"
    attributes: SemanticAttributes

    def references(self):
        return [(self.attributes.palette_id, Domain.COLOUR_PALETTE)]


def contrast_checks(palette: Palette):
    swatches = {s.id: s.value for s in palette.attributes.swatches}
    checks = []
    for theme in palette.attributes.themes:
        for pair in theme.pairs:
            roles = {**theme.roles, **theme.states.get(pair.state, {})}
            fg, bg = swatches[roles[pair.foreground]], swatches[roles[pair.background]]
            ratio = contrast_ratio(fg, bg)
            threshold = 4.5 if pair.use == "normal_text" else 3.0
            checks.append({"theme": theme.mode, **pair.model_dump(), "foreground_hex": fg,
                "background_hex": bg, "ratio": ratio, "threshold": threshold, "passes": ratio >= threshold,
                "disabled_exemption_review": pair.state == "disabled"})
    return checks


def relationship_checks(palette: Palette):
    swatches = {s.id: s.value for s in palette.attributes.swatches}
    relationship = palette.attributes.relationship
    results = []
    for theme in palette.attributes.themes:
        ids = [theme.roles[r] for r in ("primary", "secondary", "accent") if r in theme.roles]
        hues = [hsl(swatches[i]) for i in ids]
        distances = [min(abs(a["hue"] - b["hue"]), 360 - abs(a["hue"] - b["hue"]))
                     for i, a in enumerate(hues) for b in hues[i+1:]]
        state = "unknown"
        if distances and all(h["saturation"] >= .1 for h in hues):
            if relationship == "monochromatic":
                state = "pass" if max(distances) <= 15 else "fail"
            elif relationship == "analogous":
                state = "pass" if max(distances) <= 60 else "fail"
            elif relationship == "complementary":
                state = "pass" if any(150 <= d <= 180 for d in distances) else "fail"
            elif relationship == "triadic" and len(hues) == 3:
                state = "pass" if all(90 <= d <= 150 for d in distances) else "fail"
        results.append({"theme": theme.mode, "relationship": relationship, "state": state,
                        "hue_distances": distances})
    return results


class ContrastResult(Pair):
    theme: Literal["light", "dark"]
    foreground_hex: Hex
    background_hex: Hex
    ratio: float
    threshold: float
    passes: bool
    disabled_exemption_review: bool


class RelationshipResult(Contract):
    theme: Literal["light", "dark"]
    relationship: Relationship
    state: Literal["pass", "fail", "unknown"]
    hue_distances: list[float]


class ColourResult(Contract):
    schema_version: Literal["colour_system.v1"] = "colour_system.v1"
    decision: DomainDecision
    contrast: list[ContrastResult]
    relationships: list[RelationshipResult]
    limitations: list[str]


def colour_system(db, request):
    from app.visual_intelligence.service import recommend
    decision = recommend(db, Domain.COLOUR_PALETTE, request, kind="palette")
    palette = decision.selected.payload if decision.selected else None
    return ColourResult(decision=decision, contrast=contrast_checks(palette) if palette else [],
        relationships=relationship_checks(palette) if palette else [],
        limitations=["Contrast covers declared opaque sRGB pairs only. Review all rendered states.",
                     "Personality associations are contextual judgments."])


for domain, kind, schema in ((Domain.COLOUR, "theory", Theory),
    (Domain.COLOUR_PALETTE, "palette", Palette), (Domain.COLOUR_SEMANTICS, "semantics", Semantics)):
    register(domain, kind, schema)
