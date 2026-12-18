"""Preview and multidimensional evaluation. No font loading or catalogue writes."""
from typing import Annotated, Literal

from pydantic import Field, model_validator

from app.creative_engine.typography_contracts import EngineTypographyResponse
from app.typography_intelligence.contracts import Contract
from app.typography_intelligence.systems import (
    ScalePoint, SystemOptions, default_roles, scale_points, size_at,
)

State = Literal["pass", "warning", "fail", "unknown"]


class ViewportProfile(Contract):
    name: Annotated[str, Field(min_length=1, max_length=40)]
    width: Annotated[int, Field(strict=True, ge=240, le=3840)]
    height: Annotated[int, Field(strict=True, ge=240, le=2160)]


def default_profiles():
    return [ViewportProfile(name="Desktop", width=1440, height=900),
            ViewportProfile(name="Tablet", width=768, height=1024),
            ViewportProfile(name="Mobile", width=390, height=844)]


class Check(Contract):
    rule: str
    state: State
    kind: Literal["objective", "heuristic", "human_review"]
    detail: str


class Dimension(Contract):
    name: Literal["technical", "evidence", "typography", "diversity", "engine", "accessibility"]
    checks: list[Check]


class ViewportCheck(Contract):
    profile: ViewportProfile
    sizes: dict[str, float]
    checks: list[Check]


class Assessment(Contract):
    schema_version: Literal["typography_assessment.v1"] = "typography_assessment.v1"
    dimensions: list[Dimension]
    viewports: list[ViewportCheck]
    limitations: list[str]


class Sample(Contract):
    role: str
    text: str
    script: str


def samples():
    return [
        Sample(role="display", text="Community health and everyday care", script="Latn"),
        Sample(role="h1", text="Care that fits your day", script="Latn"),
        Sample(role="h2", text="Services and appointments", script="Latn"),
        Sample(role="h3", text="Before your visit", script="Latn"),
        Sample(role="h4", text="Opening hours", script="Latn"),
        Sample(role="h5", text="Accessibility information", script="Latn"),
        Sample(role="h6", text="Additional details", script="Latn"),
        Sample(role="body", text="Our fictional clinic offers routine appointments. Please bring a list of questions and allow enough time for your visit.", script="Latn"),
        Sample(role="navigation", text="Services · About · Contact", script="Latn"),
        Sample(role="button", text="Request an appointment", script="Latn"),
        Sample(role="label", text="Preferred appointment date", script="Latn"),
        Sample(role="caption", text="Illustrative information for review", script="Latn"),
        Sample(role="numbers", text="0123456789 · 10:30 · 24.50", script="Latn"),
        Sample(role="body", text="स्वास्थ्य सेवाओं की जानकारी और अपॉइंटमेंट का अनुरोध", script="Deva"),
        Sample(role="body", text="சுகாதார சேவைகள் மற்றும் சந்திப்பு விவரங்கள்", script="Taml"),
    ]


def assess(response: EngineTypographyResponse, profiles=None) -> Assessment:
    profiles = profiles or default_profiles()
    system = response.decision.system
    def check(rule, state, kind, detail):
        return Check(rule=rule, state=state, kind=kind, detail=detail)
    dimensions = []
    def dimension(name, checks):
        dimensions.append(Dimension(name=name, checks=checks))
    if not system:
        for name in ("technical", "evidence", "typography", "diversity", "accessibility"):
            dimension(name, [check("system", "unknown", "human_review", "No approved system is available for assessment.")])
        dimension("engine", [check("capabilities", "warning", "objective", "; ".join(response.issues) or response.status.value)])
        return Assessment(dimensions=dimensions, viewports=[], limitations=["Illustrative samples are not recommendations."])
    evidence = {e.id: e for e in system.evidence}
    fonts = [f for role in system.roles for f in [role.font, *(s.font for s in role.script_fonts)]]
    linked = all(set(f.evidence_ids) <= evidence.keys() and f.evidence_ids for f in fonts)
    permitted = all(f.licensing.eligibility == "eligible" for f in fonts)
    dimension("technical", [
        check("schema", "pass", "objective", "Versioned system and token bounds validated."),
        check("asset-references", "pass" if linked and permitted else "fail", "objective",
              "Selected files have linked evidence and scoped permission checks."),
        check("script-coverage", "pass" if all(set(s.font.scripts) >= set(s.scripts) for r in system.roles for s in r.script_fonts)
              else "fail", "objective", "Checks recorded override coverage, not font binaries.")])
    dimension("evidence", [check("provenance", "pass" if linked else "fail", "objective",
        "Evidence references resolve within the system."),
        check("licensing", "pass" if permitted else "fail", "objective", "Required recorded permissions are eligible; legal review remains separate.")])
    dimension("typography", [check("scale", "pass", "objective", "Role bounds and heading order were validated."),
        check("readability", "unknown", "human_review", "Review actual content, rendering and visual hierarchy."),
        check("pairing", "unknown", "heuristic", "Pairing rationale is a design judgment.")])
    alternatives = {(a.heading_family_id, a.body_family_id) for a in system.alternatives}
    dimension("diversity", [check("alternatives", "pass" if alternatives else "unknown", "objective",
        f"{len(alternatives)} distinct alternative family combinations recorded.")])
    dimension("engine", [check("output", "pass" if response.status == "recommended" else "fail", "objective",
        response.capability_state)])
    dimension("accessibility", [check(o.rule, o.state, "human_review" if o.state == "unknown" else "heuristic", o.detail)
                                for o in system.accessibility])
    viewports = []
    for profile in profiles:
        sizes = {r.key: size_at(r, profile.width) for r in system.roles}
        heading = [sizes[k] for k in ("display", "h1", "h2", "h3", "h4", "h5", "h6") if k in sizes]
        checks = [
            check("hierarchy", "pass" if heading == sorted(heading, reverse=True) else "fail", "objective",
                  "Heading sizes at this viewport."),
            check("body-size", "pass" if sizes.get("body", 0) >= 16 else "fail", "objective",
                  "Body target is at least 16px."),
            check("heading-size", "pass" if max(heading, default=0) <= 96 else "warning", "heuristic",
                  "Display and heading sizes above 96px need layout review."),
            check("line-spacing", "pass" if all(p.line_height >= 1 for r in system.roles for p in r.points) else "fail",
                  "objective", "Recorded line heights meet the minimum token bound."),
            check("text-measure", "warning" if any(p.measure_ch and p.measure_ch > 75 for r in system.roles
                  if r.key == "body" for p in r.points) else "pass", "heuristic",
                  "Body measure above 75 characters warrants reading review."),
            check("clipping", "unknown", "human_review", "Inspect rendered containers for clipped content."),
            check("overflow", "unknown", "human_review", "Inspect actual rendered layout for overflow and clipping."),
            check("wrapping", "unknown", "human_review", "Check long and multilingual content in the target browser."),
        ]
        viewports.append(ViewportCheck(profile=profile, sizes=sizes, checks=checks))
    return Assessment(dimensions=dimensions, viewports=viewports, limitations=[
        "Checks use recorded metadata and numeric tokens. Actual font files are never loaded.",
        "Visual readability, zoom, reflow, contrast states and language shaping require human review.",
        "Configured viewport profiles cannot cover every device."])


class PreviewRequest(Contract):
    engine: "EngineTypographyRequest"
    profiles: list[ViewportProfile] = Field(default_factory=default_profiles, min_length=1, max_length=8)

    @model_validator(mode="after")
    def unique(self):
        if len({p.name for p in self.profiles}) != len(self.profiles):
            raise ValueError("Viewport profile names must be unique")
        return self


from app.creative_engine.typography_contracts import EngineTypographyRequest
PreviewRequest.model_rebuild()


class PreviewResponse(Contract):
    schema_version: Literal["typography_preview.v1"] = "typography_preview.v1"
    mode: Literal["system_generic_fallback", "illustrative_generic"]
    font_rendering: Literal["generic_fallback"] = "generic_fallback"
    decision: EngineTypographyResponse
    assessment: Assessment
    samples: list[Sample]
    illustrative_points: dict[str, list[ScalePoint]]
    unrendered_assets: list[str]
    profiles: list[ViewportProfile]


def preview(db, request: PreviewRequest):
    from app.creative_engine.typography import request_typography
    response = request_typography(db, request.engine)
    system = response.decision.system
    points = {}
    if not system:
        try:
            points = scale_points(request.engine.system.scale)
        except ValueError:
            points = scale_points(SystemOptions().scale)
    assets = sorted({f"{f.family_name} / {f.asset_key}" for r in system.roles
                    for f in [r.font, *(s.font for s in r.script_fonts)]}) if system else []
    return PreviewResponse(mode="system_generic_fallback" if system else "illustrative_generic",
        decision=response, assessment=assess(response, request.profiles), samples=samples(),
        illustrative_points=points, unrendered_assets=assets, profiles=request.profiles)
