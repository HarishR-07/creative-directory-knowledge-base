"""Framework-independent responsive typography systems (M18 Stage D)."""
from hashlib import sha256
import json
from typing import Annotated, Literal

from pydantic import Field, model_validator

from app.intelligence.colors import contrast_ratio
from app.typography_intelligence.catalogue import CatalogueQuery, retrieve_catalogue
from app.typography_intelligence.contracts import (
    ApprovedReference, Contract, EvidenceItem, LicenseAssessment, RecommendationRequest,
    RecommendationResponse,
)
from app.typography_intelligence.eligibility import (
    EvaluationOptions, RoleNeed, _capability, _evaluate_asset,
)
from app.typography_intelligence.evaluation import evaluate_typography
from app.typography_intelligence.policy import EvidenceClass, RecommendationStatus
from app.typography_schemas import Code, RecordId, Style

Positive = Annotated[float, Field(gt=0, allow_inf_nan=False)]
SizePx = Annotated[float, Field(ge=14, le=160, allow_inf_nan=False)]
Ratio = Annotated[float, Field(gt=1, le=2, allow_inf_nan=False)]


class Breakpoint(Contract):
    width_px: Annotated[int, Field(strict=True, ge=200, le=10000)]
    base_px: SizePx


class RoleSpec(Contract):
    key: Code
    source: Literal["heading", "body"]
    step: Annotated[int, Field(strict=True, ge=-3, le=6)]
    min_px: SizePx = 14
    max_px: SizePx = 96
    line_height: Annotated[float, Field(ge=1, le=2.5)] = 1.5
    tracking_em: Annotated[float, Field(ge=-0.1, le=0.3)] = 0
    measure_ch: Annotated[float, Field(ge=20, le=100)] | None = None
    usage: str
    weight: Annotated[int, Field(strict=True, ge=1, le=1000)] | None = None
    style: Style | None = None
    size_multipliers: dict[int, Annotated[float, Field(ge=0.5, le=2)]] = Field(default_factory=dict)
    line_heights: dict[int, Annotated[float, Field(ge=1, le=2.5)]] = Field(default_factory=dict)

    @model_validator(mode="after")
    def bounds(self):
        if self.min_px > self.max_px:
            raise ValueError("Role size bounds are reversed")
        return self


def default_roles():
    specs = [
        ("display", "heading", 4, 28, 96, 1.1, -0.02, None),
        ("h1", "heading", 3, 26, 72, 1.15, -0.015, 26),
        ("h2", "heading", 2, 22, 56, 1.2, -0.01, 32),
        ("h3", "heading", 1, 20, 40, 1.25, 0, 40),
        ("h4", "heading", 1, 18, 32, 1.3, 0, 45),
        ("h5", "heading", 0, 16, 26, 1.35, 0, 50),
        ("h6", "heading", 0, 16, 22, 1.4, 0, 55),
        ("body-large", "body", 1, 18, 28, 1.55, 0, 65),
        ("body", "body", 0, 16, 24, 1.55, 0, 65),
        ("body-small", "body", -1, 14, 20, 1.5, 0, 65),
        ("navigation", "body", 0, 16, 22, 1.4, 0, None),
        ("button", "body", 0, 16, 22, 1.35, 0.01, None),
        ("label", "body", -1, 14, 20, 1.4, 0.01, None),
        ("caption", "body", -1, 14, 20, 1.45, 0, 70),
        ("overline", "body", -1, 14, 20, 1.4, 0.06, None),
        ("numbers", "body", 0, 16, 24, 1.4, 0, None),
        ("supporting", "body", -1, 14, 20, 1.5, 0, 65),
    ]
    return [RoleSpec(key=k, source=s, step=n, min_px=lo, max_px=hi, line_height=lh,
                     tracking_em=t, measure_ch=m, usage=k.replace("-", " "))
            for k, s, n, lo, hi, lh, t, m in specs]


class ScaleConfig(Contract):
    ratio: Ratio = 1.25
    fluid: bool = True
    breakpoints: list[Breakpoint] = Field(default_factory=lambda: [
        Breakpoint(width_px=360, base_px=16), Breakpoint(width_px=768, base_px=17),
        Breakpoint(width_px=1200, base_px=18)], min_length=1, max_length=12)
    roles: list[RoleSpec] = Field(default_factory=default_roles, min_length=7, max_length=40)
    reading_intensity: Literal["low", "normal", "high"] | None = None
    density: Literal["low", "normal", "high"] | None = None
    foreground: str | None = None
    background: str | None = None

    @model_validator(mode="after")
    def validate_scale(self):
        widths = [b.width_px for b in self.breakpoints]
        keys = [r.key for r in self.roles]
        if widths != sorted(set(widths)) or len(keys) != len(set(keys)):
            raise ValueError("Breakpoints must increase and roles must be unique")
        if not set(["display", "h1", "h2", "h3", "h4", "h5", "h6", "body"]) <= set(keys):
            raise ValueError("Display, headings and body are required")
        if self.fluid and len(widths) < 2:
            raise ValueError("Fluid scales require at least two breakpoints")
        for role in self.roles:
            if (set(role.size_multipliers) | set(role.line_heights)) - set(widths):
                raise ValueError("Role adjustments must reference configured breakpoints")
        for color in (self.foreground, self.background):
            if color is not None:
                import re
                if not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
                    raise ValueError("Colors must use #RRGGBB")
        if bool(self.foreground) != bool(self.background):
            raise ValueError("Provide both contrast colors or neither")
        return self


class ScriptOverride(Contract):
    role_keys: list[Code] = Field(min_length=1)
    scripts: list[Annotated[str, Field(pattern=r"^[A-Z][a-z]{3}$")]] = Field(min_length=1)
    languages: list[Annotated[str, Field(pattern=r"^[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})*$")]] = Field(default_factory=list)
    family_id: RecordId
    asset_key: Code
    weight: Annotated[int, Field(strict=True, ge=1, le=1000)] = 400
    style: Style = "normal"


class SystemOptions(Contract):
    scale: ScaleConfig = Field(default_factory=ScaleConfig)
    script_overrides: list[ScriptOverride] = Field(default_factory=list, max_length=40)
    generic_fallback: Literal["system-ui", "serif", "sans-serif", "monospace"] = "system-ui"

    @model_validator(mode="after")
    def overrides(self):
        keys = {r.key for r in self.scale.roles}
        seen = set()
        for override in self.script_overrides:
            for key in override.role_keys:
                if key not in keys:
                    raise ValueError("Unknown override role")
                for script in override.scripts:
                    if (key, script) in seen:
                        raise ValueError("Duplicate role/script override")
                    seen.add((key, script))
        return self


class ScalePoint(Contract):
    width_px: int
    size_px: float
    size_rem: float
    line_height: float
    tracking_em: float
    measure_ch: float | None


class SystemFont(Contract):
    family: ApprovedReference
    family_name: str
    asset_key: Code
    asset_reference: str
    asset_version: str | None
    format: str
    kind: Literal["static", "variable"]
    weight: int
    style: Style
    licensing: LicenseAssessment
    evidence_ids: list[str]
    scripts: list[str]
    languages: list[str]


class ScriptFont(Contract):
    scripts: list[str]
    languages: list[str]
    font: SystemFont
    state: Literal["recorded_verified"] = "recorded_verified"


class SystemExplanation(Contract):
    text: str
    classification: EvidenceClass
    evidence_ids: list[str] = Field(default_factory=list)


class SystemRole(Contract):
    key: Code
    usage: str
    font: SystemFont
    points: list[ScalePoint]
    interpolation: Literal["linear_clamped", "step"]
    script_fonts: list[ScriptFont]
    fallback: str
    fallback_state: Literal["configured_generic"] = "configured_generic"
    explanation: list[SystemExplanation]
    limitations: list[str] = Field(default_factory=list)


class Observation(Contract):
    rule: str
    state: Literal["pass", "warning", "unknown"]
    detail: str


class SystemAlternative(Contract):
    heading_family_id: RecordId
    body_family_id: RecordId
    origin: Literal["approved_record", "generated_heuristic"]
    score: float


class TypographySystem(Contract):
    schema_version: Literal["typography_system.v1"] = "typography_system.v1"
    system_id: str
    catalogue_fingerprint: str
    ratio: float
    breakpoints: list[int]
    roles: list[SystemRole]
    accessibility: list[Observation]
    explanations: list[SystemExplanation]
    evidence: list[EvidenceItem]
    alternatives: list[SystemAlternative]
    limitations: list[str]

    @model_validator(mode="after")
    def integrity(self):
        keys = [r.key for r in self.roles]
        if len(keys) != len(set(keys)) or self.breakpoints != sorted(set(self.breakpoints)):
            raise ValueError("System roles and breakpoints must be unique and ordered")
        evidence = {e.id for e in self.evidence}
        if len(evidence) != len(self.evidence):
            raise ValueError("Duplicate system evidence")
        for role in self.roles:
            if [p.width_px for p in role.points] != self.breakpoints:
                raise ValueError("Role points must match the system breakpoints")
            fonts = [role.font, *(s.font for s in role.script_fonts)]
            if any(f.licensing.eligibility != "eligible" or not set(f.evidence_ids) <= evidence for f in fonts):
                raise ValueError("System fonts require eligible licensing and linked evidence")
            if any(not set(e.evidence_ids) <= evidence for e in role.explanation):
                raise ValueError("Unknown role explanation evidence")
        if any(not set(e.evidence_ids) <= evidence for e in self.explanations):
            raise ValueError("Unknown system explanation evidence")
        return self


class SystemDecision(Contract):
    schema_version: Literal["typography_system_decision.v1"] = "typography_system_decision.v1"
    status: RecommendationStatus
    system: TypographySystem | None = None
    notice: RecommendationResponse | None = None

    @model_validator(mode="after")
    def state(self):
        if self.status == RecommendationStatus.RECOMMENDED:
            if not self.system or self.notice:
                raise ValueError("Recommended decisions require a system")
        elif self.system or not self.notice or self.notice.status != self.status:
            raise ValueError("Unsuccessful decisions require a matching notice")
        return self


def scale_points(config: ScaleConfig):
    """Generate bounded tokens at configured widths. Interpolation clamps outside them."""
    result = {}
    for spec in config.roles:
        points = []
        for bp in config.breakpoints:
            raw = bp.base_px * config.ratio ** spec.step * spec.size_multipliers.get(bp.width_px, 1)
            size = round(max(spec.min_px, min(spec.max_px, raw)), 3)
            lh = spec.line_heights.get(bp.width_px, spec.line_height)
            if config.reading_intensity == "high" and spec.source == "body" and spec.key.startswith("body"):
                lh = min(2.5, round(lh + 0.1, 3))
            measure = spec.measure_ch
            if config.density == "high" and measure is not None:
                measure = min(measure, 65)
            points.append(ScalePoint(width_px=bp.width_px, size_px=size, size_rem=round(size / 16, 6),
                                     line_height=lh, tracking_em=spec.tracking_em, measure_ch=measure))
        result[spec.key] = points
    hierarchy = ["display", "h1", "h2", "h3", "h4", "h5", "h6"]
    for i, bp in enumerate(config.breakpoints):
        sizes = [result[k][i].size_px for k in hierarchy]
        if sizes != sorted(sizes, reverse=True):
            raise ValueError("Heading hierarchy is inconsistent at " + str(bp.width_px))
        if result["body"][i].size_px < 16:
            raise ValueError("Body text must be at least 16px")
    return result


def size_at(role: SystemRole, width: float):
    points = role.points
    if width <= points[0].width_px:
        return points[0].size_px
    for left, right in zip(points, points[1:]):
        if width <= right.width_px:
            if role.interpolation == "step":
                return right.size_px if width == right.width_px else left.size_px
            t = (width - left.width_px) / (right.width_px - left.width_px)
            return round(left.size_px + t * (right.size_px - left.size_px), 3)
    return points[-1].size_px


def observations(config, points):
    body = points["body"]
    measure = [p.measure_ch for p in body if p.measure_ch is not None]
    result = [
        Observation(rule="minimum-size", state="pass", detail="Body size is at least 16px at all configured widths."),
        Observation(rule="line-height", state="pass" if all(p.line_height >= 1.4 for p in body) else "warning",
                    detail="Body line height target is at least 1.4."),
        Observation(rule="measure", state="unknown" if not measure else "pass" if all(m <= 80 for m in measure) else "warning",
                    detail="Body measure target is at most 80 characters."),
        Observation(rule="hierarchy", state="pass", detail="Heading sizes are ordered at every configured width."),
        Observation(rule="zoom", state="unknown", detail="Relative sizes support scaling; test browser zoom, reflow and overrides."),
    ]
    if config.foreground and config.background:
        ratio = contrast_ratio(config.foreground, config.background)
        result.append(Observation(rule="contrast", state="pass" if ratio >= 4.5 else "warning",
            detail=f"Supplied text/background contrast is {ratio:.2f}:1. Other states require review."))
    else:
        result.append(Observation(rule="contrast", state="unknown", detail="No text/background colors supplied."))
    return result


def build_typography_system(db, request: RecommendationRequest, options: EvaluationOptions | None = None,
                            system_options: SystemOptions | None = None) -> SystemDecision:
    options = EvaluationOptions.model_validate((options or EvaluationOptions()).model_dump())
    config = SystemOptions.model_validate((system_options or SystemOptions()).model_dump())
    request = RecommendationRequest.model_validate(request.model_dump())
    def failure(status, reason, fingerprint=None):
        return SystemDecision(status=status, notice=RecommendationResponse(status=status,
            catalogue_fingerprint=fingerprint, rationale=reason, reason_codes=[status.replace("_", "-")],
            missing_information=[reason]))
    try:
        points = scale_points(config.scale)
    except ValueError as error:
        return failure(RecommendationStatus.POLICY_RESTRICTED, str(error))
    evaluation_request = request
    if config.script_overrides:
        evaluation_request = request.model_copy(update={"required_scripts": [], "required_languages": []})
    report = evaluate_typography(db, evaluation_request, options)
    fp = report.fingerprint
    if report.status != "evaluated":
        return failure(RecommendationStatus(report.status), report.notice.rationale, fp)
    if report.pairs:
        pair = report.pairs[0]
        selections = {"heading": pair.heading_eligibility, "body": pair.body_eligibility}
    else:
        common = [(h, b) for h in report.heading for b in report.body if
                  h.eligibility.family_id == b.eligibility.family_id]
        if not common:
            return failure(RecommendationStatus.INSUFFICIENT_KNOWLEDGE, "No supported pairing or shared-family direction.", fp)
        h, b = common[0]
        selections = {"heading": h.eligibility, "body": b.eligibility}
    evidence = {e.id: e for e in report.evidence}
    cache = {}
    def family(key):
        if key not in cache:
            result = retrieve_catalogue(db, CatalogueQuery(kinds=["font_family"], family_id=key))
            if result.fingerprint != fp or not result.items:
                raise ValueError("Catalogue changed or a selected family is unavailable")
            cache[key] = result.items[0]
        return cache[key]

    def font(family_id, asset_key, need, scripts, languages):
        item = family(family_id)
        asset = next((a for a in item.matching_assets if a.key == asset_key), None)
        lic = next((a for a in item.asset_licenses if a.asset_key == asset_key), None)
        if not asset or not lic:
            raise ValueError("Selected asset is unavailable")
        scoped = request.model_copy(update={"required_scripts": scripts, "required_languages": languages})
        result = _evaluate_asset(item.record, asset, lic, need, scoped, options)
        if result.outcome != "eligible":
            raise ValueError("Selected asset lacks verified coverage, capabilities or licensing")
        evidence.update({e.id: e for e in result.evidence})
        return SystemFont(family=item.record.reference, family_name=item.record.payload.canonical_name,
            asset_key=asset.key, asset_reference=asset.asset_reference, asset_version=asset.asset_version,
            format=asset.format, kind=asset.kind, weight=need.weight, style=need.style,
            licensing=result.licensing.assessment, evidence_ids=sorted({e.id for e in result.evidence}),
            scripts=scripts, languages=languages)

    roles = []
    try:
        for spec in config.scale.roles:
            base = selections[spec.source]
            overrides = [o for o in config.script_overrides if spec.key in o.role_keys]
            overridden_scripts = {s for o in overrides for s in o.scripts}
            overridden_languages = {l for o in overrides for l in o.languages}
            need = options.heading if spec.source == "heading" else options.body
            need = RoleNeed.model_validate({**need.model_dump(),
                "weight": spec.weight if spec.weight is not None else need.weight,
                "style": spec.style if spec.style is not None else need.style})
            main = font(base.family_id, base.asset_key, need,
                [s for s in request.required_scripts if s not in overridden_scripts],
                [l for l in request.required_languages if l not in overridden_languages])
            scripts = []
            for override in overrides:
                override_need = RoleNeed(role=need.role, weight=override.weight, style=override.style)
                alt = font(override.family_id, override.asset_key, override_need, override.scripts, override.languages)
                scripts.append(ScriptFont(scripts=override.scripts, languages=override.languages, font=alt))
            roles.append(SystemRole(key=spec.key, usage=spec.usage, font=main, points=points[spec.key],
                interpolation="linear_clamped" if config.scale.fluid else "step", script_fonts=scripts,
                fallback=config.generic_fallback, explanation=[
                    SystemExplanation(text=f"Scale step {spec.step} uses ratio {config.scale.ratio} and configured size bounds.",
                                      classification=EvidenceClass.DESIGN_HEURISTIC),
                    SystemExplanation(text=f"Uses the eligible {spec.source} asset and its recorded weight and style.",
                                      classification=EvidenceClass.APPROVED_KNOWLEDGE, evidence_ids=main.evidence_ids),
                    SystemExplanation(text="Generic fallback is configured for rendering failures and has not been verified.",
                                      classification=EvidenceClass.UNKNOWN)],
                limitations=["Visual readability requires review in the target interface."]))
    except (ValueError, StopIteration) as error:
        return failure(RecommendationStatus.INSUFFICIENT_KNOWLEDGE, str(error) or "Invalid selected asset", fp)
    payload = [fp, request.model_dump(mode="json"), options.model_dump(mode="json"), config.model_dump(mode="json"),
               [r.model_dump(mode="json") for r in roles]]
    identity = sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    system = TypographySystem(system_id=identity, catalogue_fingerprint=fp, ratio=config.scale.ratio,
        breakpoints=[b.width_px for b in config.scale.breakpoints], roles=roles,
        accessibility=observations(config.scale, points), evidence=[evidence[k] for k in sorted(evidence)],
        explanations=[
            SystemExplanation(text="Scale bounds and role steps are configurable design heuristics.",
                              classification=EvidenceClass.DESIGN_HEURISTIC),
            SystemExplanation(text="Asset selection follows the eligible Stage C ranking.",
                              classification=EvidenceClass.APPROVED_KNOWLEDGE,
                              evidence_ids=sorted({id for r in roles for id in r.font.evidence_ids})),
            SystemExplanation(text="Context not supplied remains unknown; no accessibility conformance is asserted.",
                              classification=EvidenceClass.UNKNOWN)],
        alternatives=[SystemAlternative(heading_family_id=p.heading_family_id, body_family_id=p.body_family_id,
                      origin=p.origin, score=p.score.total) for p in report.pairs[1:]],
        limitations=report.limitations + ["Font files are not loaded or independently verified."])
    return SystemDecision(status=RecommendationStatus.RECOMMENDED, system=system)
