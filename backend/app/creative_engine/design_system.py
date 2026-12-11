"""Deterministic design-system recommendations tied to strategy and direction."""

from __future__ import annotations

from colorsys import hls_to_rgb, rgb_to_hls

from app.creative_engine.schemas import DesignSystem, DesignSystemDecision
from app.creative_engine.strategy import StrategySignal
from app.intelligence.colors import contrast_ratio


def _hex(rgb: tuple[float, float, float]) -> str:
    return "#" + "".join(f"{round(channel * 255):02X}" for channel in rgb)


def _rgb(value: str) -> tuple[float, float, float]:
    raw = value.lstrip("#")
    return tuple(int(raw[index:index + 2], 16) / 255 for index in (0, 2, 4))


def _contrast_safe_accent(candidate: str, background: str = "#FFFFFF") -> str:
    """Darken an inferred accent only as far as needed for a 4.5:1 text pair."""
    hue, lightness, saturation = rgb_to_hls(*_rgb(candidate))
    while lightness > 0.20:
        value = _hex(hls_to_rgb(hue, lightness, saturation))
        if contrast_ratio(value, background) >= 4.5:
            return value
        lightness -= 0.025
    return _hex(hls_to_rgb(hue, 0.20, saturation))


def _accent_from_direction(direction) -> tuple[str, str]:
    """Map explicit color-language cues to a provisional hue; never assert brand identity."""
    text = direction.colour_strategy.casefold()
    cues = (
        (("warm", "welcoming", "human", "approachable"), "#9A4D24", "Warmth and approachability named in the selected direction"),
        (("growth", "natural", "sustainable", "care"), "#28634B", "Growth or care language named in the selected direction"),
        (("creative", "expressive", "imaginative", "distinctive"), "#60459A", "Expressive language named in the selected direction"),
        (("energy", "bold", "urgent", "action"), "#A53D2F", "Energy or action language named in the selected direction"),
        (("technical", "precise", "trust", "clear", "focused"), "#315B68", "Precision or clarity language named in the selected direction"),
    )
    for words, color, rationale in cues:
        if any(word in text for word in words):
            return _contrast_safe_accent(color), rationale
    return "#315B68", "No explicit hue cue was available; a provisional muted accent is supplied for review."


def build_design_system(brand, strategy, direction, evidence, constraints=None) -> DesignSystem:
    """Build a reviewable design system from the brief, strategy and chosen direction."""
    evidence_by_category: dict[str, list[str]] = {}
    for item in evidence:
        if item.relationship != "weak_or_insufficient_match" and item.review_status == "approved":
            evidence_by_category.setdefault(item.category.casefold(), []).append(item.evidence_id)

    def evidence_for(*categories: str) -> list[str]:
        return sorted({identifier for category in categories for identifier in evidence_by_category.get(category, [])})

    attrs = {}
    signals = {}
    for name, signal in strategy:
        if isinstance(signal, StrategySignal):
            signals[name] = signal
            attrs[name] = signal.source_attributes
    unknowns = list(strategy.unknowns)

    supplied = list(brand.existing_visual_identity.colors)
    accent, accent_reason = _accent_from_direction(direction)
    if supplied:
        accent = supplied[0].upper()
        accent_origin = "user_provided"
        accent_reason = "Uses the first color supplied in the existing visual identity; its semantic role needs owner confirmation."
    else:
        accent_origin = "provisional"

    colors = [
        {"name": "page", "value": "#FFFFFF", "role": "background", "origin": "provisional", "confidence": "low", "rationale": "Neutral canvas proposal; verify against actual content and brand assets."},
        {"name": "surface", "value": "#F4F5F6", "role": "surface", "origin": "provisional", "confidence": "low", "rationale": "Separates grouped content without adding a new brand claim."},
        {"name": "text", "value": "#202124", "role": "body_text", "origin": "provisional", "confidence": "medium", "rationale": "Dark neutral supports readable text on the proposed light canvas."},
        {"name": "border", "value": "#D1D5DB", "role": "border", "origin": "provisional", "confidence": "low", "rationale": "Quiet boundary token; confirm visibility in each component."},
        {"name": "action", "value": accent, "role": "accent", "origin": accent_origin, "confidence": "high" if supplied else "low", "rationale": accent_reason},
    ]
    for token in colors:
        token["contrast_on_page"] = round(contrast_ratio(token["value"], "#FFFFFF"), 2)
        token["evidence_ids"] = evidence_by_category.get("color", [])

    product_complexity = strategy.product_complexity.value
    dense = any(term in product_complexity for term in ("multi-step", "technical"))
    layout = {
        "spacing_scale_px": [4, 8, 12, 16, 24, 32, 48, 64, 96],
        "content_width_px": {"reading": 720, "workspace": 1200},
        "density": "compact, with grouped comparison details" if dense else "comfortable, with one primary task per section",
        "grid_rule": "Use columns only when they aid comparison; collapse to one column when content or controls no longer fit.",
        "responsive_rule": "Set breakpoints from content fit and interaction needs, not device labels.",
    }
    multi_audience = "multiple" in strategy.audience_emphasis.value
    components = [
        {"pattern": "primary_action", "selection": strategy.primary_conversion.value, "behavior": "One visually dominant action per decision context; label with the supplied action."},
        {"pattern": "content_path", "selection": "role-based routes" if multi_audience else "single audience path", "behavior": "Keep audience routes distinct only when the brief names multiple audiences."},
        {"pattern": "proof_block", "selection": strategy.proof_need.value, "behavior": "Render only owner-supplied and verified proof; omit the block when none exists."},
        {"pattern": "comparison", "selection": "decision table or grouped cards" if dense else "short option cards only when alternatives exist", "behavior": "Show only supplied attributes; preserve a readable mobile sequence."},
        {"pattern": "form", "selection": strategy.primary_conversion.value, "behavior": "Request only fields needed to complete the stated action; disclose unknown processing details."},
    ]
    all_constraints = list(brand.restrictions) + list(constraints or [])
    no_motion = any(term in constraint.casefold() for constraint in all_constraints for term in ("no motion", "no animation", "avoid animation"))
    interactions = [
        {"pattern": "navigation", "behavior": "Keyboard operable, named controls, visible focus and announced expanded state."},
        {"pattern": "feedback", "behavior": "Keep validation and completion states visible in text; do not rely on color or motion alone."},
        {"pattern": "motion", "behavior": "No motion recommendations due to the supplied restriction." if no_motion else "Use motion only to clarify state or sequence; honor reduced-motion settings and provide a static equivalent."},
    ]
    typography = [
        {"role": "display", "family": "system-ui", "weight": 650, "size_px": {"mobile": 32, "desktop": 48}, "line_height": 1.1, "fallbacks": ["Arial", "sans-serif"], "licensing": "System stack; verify rendered availability and legibility."},
        {"role": "body", "family": "system-ui", "weight": 400, "size_px": {"mobile": 16, "desktop": 18}, "line_height": 1.55, "fallbacks": ["Arial", "sans-serif"], "licensing": "System stack; verify rendered availability and legibility."},
        {"role": "interface", "family": "system-ui", "weight": 550, "size_px": {"mobile": 16, "desktop": 16}, "line_height": 1.35, "fallbacks": ["Arial", "sans-serif"], "licensing": "System stack; verify rendered availability and legibility."},
    ]
    decisions = {
        "color": DesignSystemDecision(recommendation="Use semantic color tokens and test actual foreground/background states.", rationale=accent_reason, origin=accent_origin, confidence="high" if supplied else "low", source_attributes=["existing_visual_identity.colors"] if supplied else [], evidence_ids=evidence_by_category.get("color", []), assumptions=[] if supplied else ["Provisional accent hue derived from the selected direction's stated color language."]),
        "typography": DesignSystemDecision(recommendation="Start with a system sans-serif stack and responsive role scale.", rationale=f"The selected direction calls for: {direction.typography_strategy}", origin="system_inference", confidence="medium", source_attributes=["selected_direction.typography_strategy"], evidence_ids=evidence_for("typography")),
        "layout": DesignSystemDecision(recommendation=layout["density"], rationale=f"Content density follows the strategy's product complexity signal: {product_complexity}.", origin="system_inference", confidence="medium", source_attributes=attrs["product_complexity"], evidence_ids=evidence_for("layout")),
        "components": DesignSystemDecision(
            recommendation=(
                f"Use {'role-based routes' if multi_audience else 'one audience path'}; "
                f"make '{strategy.primary_conversion.value}' the primary action; "
                f"show '{strategy.proof_need.value}' only when owner-verified."
            ),
            rationale=f"Audience: {strategy.audience_emphasis.value}; journey: {strategy.journey.value}; content: {strategy.content_need.value}.",
            origin="system_inference", confidence="medium",
            source_attributes=sorted({key for values in attrs.values() for key in values}),
            evidence_ids=evidence_for("ux", "component")),
        "interaction": DesignSystemDecision(recommendation=interactions[-1]["behavior"], rationale=f"Interaction restraint follows the selected direction and stated restrictions. {direction.ux_interaction_philosophy}", origin="system_inference", confidence="medium", source_attributes=["selected_direction.ux_interaction_philosophy", "brand.restrictions"], evidence_ids=evidence_for("motion", "accessibility")),
        "visual_assets": DesignSystemDecision(recommendation="Use verified brand assets or clearly marked illustrative assets; do not imply customers, outcomes or product capabilities.", rationale=f"Asset treatment follows the selected direction: {direction.imagery_approach}", origin="system_inference", confidence="medium", source_attributes=["selected_direction.imagery_approach"], evidence_ids=evidence_for("imagery", "visual")),
    }
    validation = {
        "contrast": [{"token": token["name"], "foreground": token["value"], "background": "#FFFFFF", "ratio": token["contrast_on_page"], "meets_4_5": token["contrast_on_page"] >= 4.5} for token in colors if token["role"] in {"body_text", "accent"}],
        "evidence_ids_validated": True,
        "evidence_ids": sorted({identifier for token in colors for identifier in token["evidence_ids"]} | {identifier for decision in decisions.values() for identifier in decision.evidence_ids}),
        "review_required": ["Check contrast in every rendered state and size", "Confirm color roles and supplied brand assets", "Review typography in target languages and browsers", "Validate layout and interaction behavior with users"],
    }
    return DesignSystem(
        strategy_signals=signals, strategy_unknowns=unknowns,
        color_tokens=colors, typography_roles=typography,
        layout_tokens=layout, component_patterns=components, interaction_patterns=interactions,
        visual_asset_guidance={"recommendation": "Use actual, authorized product/service imagery where available; otherwise use labeled illustration or neutral placeholders.", "direction": direction.imagery_approach, "avoid": ["fabricated testimonials or outcomes", "unverified product screens", "decorative assets that obscure task information"], "motion_3d": "No generated assets, paid APIs, or 3D dependency is required."},
        decisions=decisions, validation=validation,
    )
