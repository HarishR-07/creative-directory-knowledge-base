"""Opt-in Creative Engine adapter for typography intelligence."""
from sqlalchemy.exc import SQLAlchemyError

from app.creative_engine.typography_contracts import (
    EngineTypographyRequest, EngineTypographyResponse, TypographyTokens,
)
from app.typography_intelligence.contracts import RecommendationResponse
from app.typography_intelligence.policy import RecommendationStatus
from app.typography_intelligence.systems import SystemDecision, build_typography_system


def request_from_brief(brand, payload):
    """Fill missing context from explicit brief fields only."""
    data = payload.model_dump()
    ctx = data["context"]
    for key, value in (("organization_type", brand.industry), ("audience", brand.target_audience),
                       ("brand_personality", brand.brand_personality),
                       ("website_purpose", "; ".join(brand.objectives) or None)):
        if not ctx.get(key) and value:
            ctx[key] = value
    return EngineTypographyRequest.model_validate(data)


def _css_string(value):
    return '"' + "".join(c if c.isascii() and (c.isalnum() or c in " -_") else
                         "\\" + format(ord(c), "x") + " " for c in value) + '"'


def _css(system, generic_fallbacks=True):
    """Generate custom properties only. Font files and URLs are never emitted."""
    blocks = []
    def declarations(role, point, size):
        prefix = "--type-" + role.key
        family = _css_string(role.font.family_name) + (f", {role.fallback}" if generic_fallbacks else "")
        script_tokens = []
        for entry in role.script_fonts:
            for script in entry.scripts:
                key = f"{prefix}-script-{script.lower()}"
                script_tokens.extend([f"{key}-family: {_css_string(entry.font.family_name)};",
                                      f"{key}-weight: {entry.font.weight};", f"{key}-style: {entry.font.style};"])
        return [f"{prefix}-family: {family};",
                f"{prefix}-weight: {role.font.weight};", f"{prefix}-style: {role.font.style};",
                f"{prefix}-size: {size};", f"{prefix}-leading: {point.line_height:g};",
                f"{prefix}-tracking: {point.tracking_em:g}em;",
                *([f"{prefix}-measure: {point.measure_ch:g}ch;"] if point.measure_ch is not None else []), *script_tokens]
    def block(lines, width=None):
        text = ":root {\n  " + "\n  ".join(lines) + "\n}"
        return f"@media (min-width: {width}px) {{\n{text}\n}}" if width is not None else text
    for index, width in enumerate(system.breakpoints):
        lines = []
        for role in system.roles:
            point = role.points[index]
            size = f"{point.size_rem:g}rem"
            if role.interpolation == "linear_clamped" and index + 1 < len(role.points):
                right = role.points[index + 1]
                slope = (right.size_px - point.size_px) / (right.width_px - point.width_px)
                intercept = (point.size_px - slope * point.width_px) / 16
                op = "+" if slope >= 0 else "-"
                lo, hi = sorted((point.size_rem, right.size_rem))
                size = f"clamp({lo:g}rem, calc({intercept:g}rem {op} {abs(slope)*100:g}vw), {hi:g}rem)"
            lines.extend(declarations(role, point, size))
        blocks.append(block(lines, width if index else None))
    output = "\n".join(blocks)
    if "@font-face" in output.casefold() or "url(" in output.casefold():
        raise ValueError("Unsafe CSS output")
    return output


def request_typography(db, payload: EngineTypographyRequest) -> EngineTypographyResponse:
    payload = EngineTypographyRequest.model_validate(payload.model_dump())
    caps, options = payload.capabilities, payload.evaluation
    issues = []
    def failure(status, capability_state, messages):
        notice = RecommendationResponse(status=status, rationale="; ".join(messages),
            reason_codes=["engine-typography-unavailable"], missing_information=messages)
        return EngineTypographyResponse(status=status, capability_state=capability_state,
            decision=SystemDecision(status=status, notice=notice), issues=messages)
    formats = [f for f in options.supported_formats if f in caps.formats] if options.supported_formats else caps.formats
    if not formats:
        issues.append("No supported font format is declared")
    if payload.output_format == "tokens" and not caps.token_output:
        issues.append("Design-token output is unsupported")
    if payload.output_format == "css" and not caps.css_properties:
        issues.append("CSS custom properties are unsupported")
    if not caps.relative_units:
        issues.append("Relative text units are unsupported")
    if payload.context.responsive.supports_text_resize and not caps.text_resize:
        issues.append("Text resizing is unsupported")
    if payload.context.responsive.supports_spacing_overrides and not caps.spacing_overrides:
        issues.append("Text spacing overrides are unsupported")
    bounds = payload.context.responsive
    widths = [b.width_px for b in payload.system.scale.breakpoints]
    if bounds.viewport_min_px is not None and (widths[0] > bounds.viewport_min_px or widths[-1] < bounds.viewport_max_px):
        issues.append("Configured breakpoints do not cover the requested viewport bounds")
    if payload.system.scale.fluid and not caps.fluid_sizes:
        issues.append("Fluid sizing is unsupported")
    if len(payload.system.scale.breakpoints) > 1 and not caps.breakpoints:
        issues.append("Breakpoint output is unsupported")
    if payload.system.script_overrides and not caps.script_fallbacks:
        issues.append("Script-specific fallback assets are unsupported")
    if set(payload.context.required_scripts) - set(caps.scripts):
        issues.append("Required scripts exceed declared engine support")
    for need in (options.heading, options.body):
        if (need.kind == "variable" or need.axes or need.optical_sizing) and not caps.variable_fonts:
            issues.append("Variable font assets are unsupported")
        if need.weight not in caps.weights:
            issues.append(f"Weight {need.weight} is unsupported")
    for spec in payload.system.scale.roles:
        if spec.weight is not None and spec.weight not in caps.weights:
            issues.append(f"Role weight {spec.weight} is unsupported")
    for override in payload.system.script_overrides:
        if override.weight not in caps.weights or set(override.scripts) - set(caps.scripts):
            issues.append("A script override exceeds engine weight or script support")
    if issues:
        return failure(RecommendationStatus.POLICY_RESTRICTED, "requires_new_capability", sorted(set(issues)))
    data = options.model_dump()
    data["supported_formats"] = formats
    if not caps.variable_fonts:
        for role in ("heading", "body"):
            data[role]["kind"] = "static"
    try:
        decision = build_typography_system(db, payload.context, type(options).model_validate(data), payload.system)
        if decision.status != RecommendationStatus.RECOMMENDED:
            return EngineTypographyResponse(status=decision.status, capability_state="supported_now", decision=decision)
        system = decision.system
        if any(r.font.kind == "variable" or any(s.font.kind == "variable" for s in r.script_fonts)
               for r in system.roles) and not caps.variable_fonts:
            return failure(RecommendationStatus.POLICY_RESTRICTED, "requires_new_capability",
                           ["Selected asset requires variable-font support"])
        if not caps.generic_fallbacks:
            issues.append("Generic fallback declarations require manual handling")
        if any(o.rule == "contrast" and o.state != "pass" for o in system.accessibility):
            issues.append("Accessibility and rendering checks remain for review")
        state = "supported_with_limitations" if issues else "supported_now"
        tokens = TypographyTokens(system_id=system.system_id, breakpoints=system.breakpoints,
                                  roles=system.roles) if payload.output_format == "tokens" else None
        css = _css(system, caps.generic_fallbacks) if payload.output_format == "css" else None
        return EngineTypographyResponse(status=decision.status, capability_state=state,
            decision=decision, tokens=tokens, css=css, issues=issues)
    except (SQLAlchemyError, ValueError):
        return failure(RecommendationStatus.INSUFFICIENT_KNOWLEDGE, "supported_with_limitations",
                       ["Typography evaluation is unavailable or its output could not be validated"])


def project_blueprint_typography(blueprint, response):
    """Project a successful system into the existing blueprint's legacy fields."""
    if response.status != RecommendationStatus.RECOMMENDED:
        return
    from app.creative_engine.schemas import BlueprintTypography, DesignSystemTypographyRole
    system = response.decision.system
    roles = {r.key: r for r in system.roles}
    blueprint.typography_system = [BlueprintTypography(
        family=r.font.family_name, role=r.key, weight=str(r.font.weight), fallbacks=[r.fallback],
        usage=f"Responsive system {system.system_id}; exact values are in the attached typography system.",
        rationale="M18 eligible asset and bounded scale.",
        licensing_status="Recorded permissions checked for the declared deployment; review conditions before use.")
        for r in system.roles]
    mapping = [("display", "display"), ("body", "body"), ("navigation", "interface")]
    if all(key in roles and 100 <= roles[key].font.weight <= 900 for key, _ in mapping):
        blueprint.design_system.typography_roles = [DesignSystemTypographyRole(
            role=legacy, family=roles[key].font.family_name, weight=roles[key].font.weight,
            size_px={"mobile": round(roles[key].points[0].size_px), "desktop": round(roles[key].points[-1].size_px)},
            line_height=roles[key].points[0].line_height, fallbacks=[roles[key].fallback],
            licensing="See the attached M18 system for recorded permissions.")
            for key, legacy in mapping]
    else:
        blueprint.completeness.setdefault("human_review_required", []).append(
            "The legacy design-system projection cannot represent this role configuration; use the attached M18 system.")
    blueprint.visual_strategy["typography"] = f"Opt-in M18 system {system.system_id}"
