"""Deterministic design-system recommendations tied to supplied context."""

from __future__ import annotations

from colorsys import hls_to_rgb, rgb_to_hls
import re

from app.creative_engine.schemas import DesignSystem, DesignSystemDecision
from app.creative_engine.strategy import StrategySignal
from app.intelligence.colors import contrast_ratio
from app.creative_engine.context_profiles import brief_profile


_HUE_CUES = (
    (("sensory", "material", "crafted", "measured"), "#70513C", "Material or crafted visual character was explicitly supplied"),
    (("community-minded", "inclusive", "hopeful", "encouraging"), "#28634B", "Inclusive or community-led character was explicitly supplied"),
    (("calm", "reassuring", "trustworthy", "steady", "dependable"), "#496B72", "Calm or dependable character was explicitly supplied"),
    (("warm", "welcoming", "approachable", "personal", "relaxed"), "#9A4D24", "Warmth or approachability was explicitly supplied"),
    (("natural", "sustainable", "care"), "#28634B", "A natural, sustainability or care trait was explicitly supplied"),
    (("playful", "creative", "imaginative", "expressive"), "#60459A", "A playful or expressive trait was explicitly supplied"),
    (("bold", "energetic"), "#A53D2F", "A bold or energetic trait was explicitly supplied"),
    (("technical", "precise", "precision"), "#315B68", "A technical or precise trait was explicitly supplied"),
)
_DISPLAY_CUES = ("editorial", "literary", "heritage", "traditional", "crafted", "craftsmanship", "elegant")
_READING_CUES = ("long-form", "long form", "articles", "research reports", "curriculum", "course materials", "reading")


def _hex(rgb: tuple[float, float, float]) -> str:
    return "#" + "".join(f"{round(channel * 255):02X}" for channel in rgb)


def _rgb(value: str) -> tuple[float, float, float]:
    raw = value.lstrip("#")
    return tuple(int(raw[index:index + 2], 16) / 255 for index in (0, 2, 4))


def _contrast_safe_accent(candidate: str, background: str = "#FFFFFF") -> str:
    """Darken a system-proposed accent only as far as needed for text contrast."""
    hue, lightness, saturation = rgb_to_hls(*_rgb(candidate))
    while lightness > 0.20:
        value = _hex(hls_to_rgb(hue, lightness, saturation))
        if contrast_ratio(value, background) >= 4.5:
            return value
        lightness -= 0.025
    return _hex(hls_to_rgb(hue, 0.20, saturation))


def _words(value: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", value.casefold()))


def _accent_from_brand(brand, contextual=True) -> tuple[str, str, str, list[str], list[str]]:
    supplied = list(brand.existing_visual_identity.colors)
    if supplied:
        return (
            supplied[0].upper(),
            "Preserves the first user-supplied identity color; its semantic role and accessible pairings need review.",
            "user_provided",
            ["existing_visual_identity.colors"],
            ["Use a neutral action token if the supplied color fails the intended contrast check."],
        )

    profile = brief_profile(brand) if contextual else None
    if profile:
        return (_contrast_safe_accent(profile["accent"]), profile["accent_reason"],
                "system_inference", ["brand.industry"],
                ["Confirm the proposed color with the brand owner and test actual state pairings."])

    cue_fields = {
        "brand_personality": " ".join(brand.brand_personality),
        "preferences": " ".join(brand.preferences),
        "market_positioning": brand.market_positioning or "",
    }
    for terms, color, rationale in _HUE_CUES:
        for field, text in cue_fields.items():
            if _words(text) & set(terms):
                return (
                    _contrast_safe_accent(color), rationale,
                    "system_inference", [f"brand.{field}"],
                    ["Keep a neutral accent until the brand owner confirms this visual interpretation."],
                )
    return (
        "#315B68",
        "No supplied visual color or specific style cue supports a distinctive hue; this shared neutral accent is provisional.",
        "provisional", [],
        ["Keep the palette neutral and ask for identity guidance before selecting a distinctive accent."],
    )


def _typography_profile(brand, strategy, contextual=True) -> tuple[list[dict], str, str, list[str], list[str]]:
    style_text = " ".join((brand.brand_personality or []) + (brand.preferences or []) + [brand.market_positioning or ""])
    display_style = bool(_words(style_text) & set(_DISPLAY_CUES))
    reading_text = " ".join((brand.products_services or []) + [brand.business_description, strategy.content_need.value]).casefold()
    reading_focused = any(cue in reading_text for cue in _READING_CUES)
    display_family = "Georgia" if display_style else "system-ui"
    display_fallbacks = ["Times New Roman", "serif"] if display_style else ["Arial", "sans-serif"]
    roles = [
        {"role": "display", "family": display_family, "weight": 650, "size_px": {"mobile": 32, "desktop": 48}, "line_height": 1.15 if display_style else 1.1, "fallbacks": display_fallbacks, "licensing": "System-installed family; confirm platform availability and test rendered legibility."},
        {"role": "body", "family": "system-ui", "weight": 400, "size_px": {"mobile": 16, "desktop": 18}, "line_height": 1.65 if reading_focused else 1.55, "fallbacks": ["Arial", "sans-serif"], "licensing": "System stack; confirm platform availability and test rendered legibility."},
        {"role": "interface", "family": "system-ui", "weight": 550, "size_px": {"mobile": 16, "desktop": 16}, "line_height": 1.4 if reading_focused else 1.35, "fallbacks": ["Arial", "sans-serif"], "licensing": "System stack; confirm platform availability and test rendered legibility."},
    ]
    profile = brief_profile(brand) if contextual else None
    if profile:
        licensing = "Proposed family only. Verify the specific font asset, license and language coverage before use."
        roles[0].update(family=profile["display"], weight=600,
                        fallbacks=["Georgia", "serif"] if profile["display"] == "Source Serif 4" else ["Arial", "sans-serif"],
                        licensing=licensing)
        roles[1].update(family="Source Sans 3", licensing=licensing)
        roles[2].update(family="Source Sans 3", licensing=licensing)
        return roles, "system_inference", "A provisional display and interface hierarchy follows the supplied industry context. Confirm identity and language coverage.", ["brand.industry"], ["Use a tested system stack until font assets are verified."]
    attributes = []
    if display_style:
        attributes.extend(key for key, value in (("brand_personality", brand.brand_personality), ("preferences", brand.preferences), ("market_positioning", brand.market_positioning)) if value and (_words(" ".join(value) if isinstance(value, list) else value) & set(_DISPLAY_CUES)))
    if reading_focused:
        attributes.extend(["products_services", "strategy.content_need"])
    if not attributes:
        return roles, "provisional", "A system stack preserves availability and readable defaults; the brief does not justify a distinctive typeface.", [], ["Keep the system stack until visual identity, target language and font requirements are confirmed."]
    rationale_parts = []
    if display_style:
        rationale_parts.append("A serif display role is a low-confidence interpretation of an explicitly supplied editorial or crafted style cue")
    if reading_focused:
        rationale_parts.append("roomier text spacing supports the supplied reading-heavy content context")
    return roles, "system_inference", "; ".join(rationale_parts) + ".", sorted(set(attributes)), ["Use system-ui for all roles if the display-style interpretation does not fit the approved identity."]


def build_design_system(brand, strategy, direction, evidence, constraints=None, *, contextual=True) -> DesignSystem:
    """Build a reviewable design system from the brief, strategy and chosen direction."""
    evidence_by_category: dict[str, list[str]] = {}
    for item in evidence:
        if item.relationship != "weak_or_insufficient_match" and item.review_status == "approved":
            evidence_by_category.setdefault(item.category.casefold(), []).append(item.evidence_id)

    def evidence_for(*categories: str) -> list[str]:
        # These token and composition choices are contextual proposals. Category
        # matches alone do not establish support for the specific choice.
        if contextual:
            return []
        return sorted({identifier for category in categories for identifier in evidence_by_category.get(category, [])})

    attrs = {}
    signals = {}
    for name, signal in strategy:
        if isinstance(signal, StrategySignal):
            signals[name] = signal
            attrs[name] = signal.source_attributes
    unknowns = list(strategy.unknowns)

    accent, accent_reason, accent_origin, accent_attributes, accent_alternatives = _accent_from_brand(brand, contextual)
    accent_confidence = "high" if accent_origin == "user_provided" else "low" if accent_origin == "system_inference" else "unknown"
    accent_evidence = evidence_for("color")
    colors = [
        {"name": "page", "value": "#FFFFFF", "role": "background", "origin": "provisional", "confidence": "low", "rationale": "Neutral light canvas proposal; validate against supplied assets and actual content."},
        {"name": "surface", "value": "#F4F5F6", "role": "surface", "origin": "provisional", "confidence": "low", "rationale": "Neutral grouping surface; validate separation and contrast in rendered components."},
        {"name": "text", "value": "#202124", "role": "body_text", "origin": "provisional", "confidence": "low", "rationale": "Dark neutral proposed for readable text on the light canvas; test each real pairing."},
        {"name": "border", "value": "#D1D5DB", "role": "border", "origin": "provisional", "confidence": "low", "rationale": "Quiet boundary proposal; ensure meaningful control boundaries meet their applicable contrast requirement."},
        {"name": "action", "value": accent, "role": "accent", "origin": accent_origin, "confidence": accent_confidence, "rationale": accent_reason},
    ]
    for token in colors:
        token["contrast_on_page"] = round(contrast_ratio(token["value"], "#FFFFFF"), 2)
        token["evidence_ids"] = accent_evidence if token["role"] == "accent" else []

    product_complexity = strategy.product_complexity.value
    dense = any(term in product_complexity for term in ("multi-step", "technical"))
    layout = {
        "spacing_scale_px": [4, 8, 12, 16, 20, 24, 32, 48, 64] if dense else [4, 8, 12, 16, 24, 32, 48, 64, 96],
        "content_width_px": {"reading": 680 if dense else 720, "workspace": 1280 if dense else 1200},
        "density": "compact, with grouped comparison details" if dense else "comfortable, with one primary task per section",
        "grid_rule": "Use columns only when they aid comparison; collapse to one column when content or controls no longer fit.",
        "responsive_rule": "Set breakpoints from content fit and interaction needs, not device labels.",
    }
    audience = strategy.audience_emphasis.value
    multi_audience = "multiple" in audience
    if multi_audience:
        content_path = "role-based routes"
    elif "technical" in audience:
        content_path = "technical evaluation path"
    elif "decision-makers" in audience:
        content_path = "capability and risk review path"
    elif "end users" in audience or "one stated audience" in audience:
        content_path = "single audience task path"
    else:
        content_path = "audience path to confirm"

    business_model = strategy.business_model.value
    conversion_paths = (
        (("transaction", "commerce"), "product selection and purchase"),
        (("software", "saas", "subscription"), "product evaluation and activation"),
        (("appointment", "consultation", "service"), "service fit and enquiry"),
        (("platform", "marketplace"), "audience-specific offer and participation"),
    )
    conversion_path = next((selection for terms, selection in conversion_paths if any(term in business_model for term in terms)), "stated action path")
    components = [
        {"pattern": "primary_action", "selection": strategy.primary_conversion.value, "behavior": "One visually dominant action per decision context; label with the supplied action."},
        {"pattern": "content_path", "selection": content_path, "behavior": "Structure routes from the stated audience roles; audience needs remain unvalidated."},
        {"pattern": "conversion_flow", "selection": conversion_path, "behavior": f"Fit the flow to the classified business-model hypothesis ({business_model}) and preserve the supplied primary action."},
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
    profile = brief_profile(brand) if contextual else None
    if profile:
        layout["context_composition"] = profile["layout"]
        components.append({"pattern": "context_sequence", "selection": profile["layout"],
                           "behavior": "Reflow the sequence in reading order on narrow screens."})
        if not no_motion:
            interactions.append({"pattern": "context_feedback", "behavior": profile["interaction"]})

    typography, typography_origin, typography_reason, typography_attributes, typography_alternatives = _typography_profile(brand, strategy, contextual)
    typography_confidence = "low" if typography_origin in {"system_inference", "provisional"} else "unknown"
    text_contrast_failures = [
        {"token": token["name"], "foreground": token["value"], "background": "#FFFFFF", "ratio": contrast_ratio(token["value"], "#FFFFFF"),
         "guidance": "Preserve the supplied brand color, but do not use it as text on white. For an accent-filled control, use a separately tested foreground color and confirm each state."}
        for token in colors if token["role"] in {"body_text", "accent"} and contrast_ratio(token["value"], "#FFFFFF") < 4.5
    ]
    decisions = {
        "color": DesignSystemDecision(
            recommendation=("Preserve the supplied accent color and confirm its semantic role." if accent_origin == "user_provided" else "Use a provisional shared neutral accent; request identity guidance before choosing a distinctive hue." if accent_origin == "provisional" else "Use the provisional industry accent and confirm it with the brand owner." if "brand.industry" in accent_attributes else "Use a provisional accent derived from an explicitly supplied style cue; confirm it with the brand owner."),
            rationale=accent_reason, origin=accent_origin, confidence=accent_confidence,
            source_attributes=accent_attributes, evidence_ids=accent_evidence,
            assumptions=[] if accent_origin == "user_provided" else ["The proposed accent is not an established brand identity."],
            constraints_considered=["Preserve supplied identity colors.", "Meet applicable contrast requirements for each real text and control pairing."],
            alternatives_considered=accent_alternatives),
        "typography": DesignSystemDecision(
            recommendation=(f"Use {typography[0]['family']} for display and {typography[1]['family']} for body and {typography[2]['family']} for interface roles."
                            if profile else f"Use {typography[0]['family']} for display and system-ui for body and interface roles."),
            rationale=typography_reason, origin=typography_origin, confidence=typography_confidence,
            source_attributes=typography_attributes, evidence_ids=evidence_for("typography"),
            assumptions=["Typeface suitability and target-language rendering require design review."],
            constraints_considered=(["Verify asset licensing, language coverage, rendering and readability before use."] if profile else
                                   ["Use system-installed families only; verify rendering, licensing and readability."]),
            alternatives_considered=typography_alternatives),
        "layout": DesignSystemDecision(
            recommendation=profile["layout"] if profile else layout["density"],
            rationale=(f"The supplied industry suggests this provisional sequence. Content density follows {product_complexity}." if profile else f"Content density follows the strategy's product-complexity signal: {product_complexity}."),
            origin="system_inference", confidence="low", source_attributes=sorted(set(attrs["product_complexity"] + attrs["content_need"] + (["brand.industry"] if profile else []))),
            evidence_ids=evidence_for("layout"), assumptions=["Density and widths are provisional until content and responsive behavior are tested."],
            constraints_considered=["Keep reading width bounded and reflow content when it no longer fits."],
            alternatives_considered=["Use the comfortable spacing scale for low-density editorial pages."]),
        "components": DesignSystemDecision(
            recommendation=(f"{profile['layout']} Make '{strategy.primary_conversion.value}' the primary action; show proof only when owner-verified." if profile else f"Use {content_path}; fit the conversion flow to {conversion_path}; make '{strategy.primary_conversion.value}' the primary action; show '{strategy.proof_need.value}' only when owner-verified."),
            rationale=f"Audience: {audience}; model: {business_model}; journey: {strategy.journey.value}; content: {strategy.content_need.value}.",
            origin="system_inference", confidence="low",
            source_attributes=sorted({key for values in attrs.values() for key in values}), evidence_ids=evidence_for("ux", "component"),
            assumptions=["Audience, journey and business-model classifications are deterministic planning hypotheses."],
            constraints_considered=["Preserve the user-supplied action.", "Do not imply unverified proof, capabilities or audience needs."],
            alternatives_considered=["Use a single task path when separate audience routes are not supported by the brief."]),
        "interaction": DesignSystemDecision(
            recommendation=interactions[-1]["behavior"], rationale=f"Interaction restraint follows the selected direction and stated restrictions. {direction.ux_interaction_philosophy}",
            origin="system_inference", confidence="low", source_attributes=["selected_direction.ux_interaction_philosophy", "brand.restrictions"],
            evidence_ids=evidence_for("motion", "accessibility"),
            constraints_considered=all_constraints + ["All controls remain keyboard operable and have visible focus."],
            alternatives_considered=["Use a static equivalent when motion does not clarify a required state or sequence."]),
        "visual_assets": DesignSystemDecision(
            recommendation=profile["imagery"] if profile else "Use verified brand assets or clearly marked illustrative assets; do not imply customers, outcomes or product capabilities.",
            rationale=f"Asset treatment follows the selected direction: {direction.imagery_approach}", origin="system_inference", confidence="low",
            source_attributes=["selected_direction.imagery_approach", "brand.existing_visual_identity"], evidence_ids=evidence_for("imagery", "visual"),
            constraints_considered=["Use authorized assets only.", "Do not add 3D or elaborate motion without a stated communication need."],
            alternatives_considered=["Use a neutral placeholder when no verified asset serves the task."]),
    }
    visual_unknowns = []
    if accent_origin == "provisional":
        visual_unknowns.append("visual_personality_and_color_direction")
    if brand.existing_visual_identity.colors:
        visual_unknowns.append("semantic_roles_and_pairwise_accessibility_of_supplied_colors")
    if not brand.products_services and not brand.business_description:
        visual_unknowns.append("content_density_and_reading_context")

    validation = {
        "contrast": [{"token": token["name"], "foreground": token["value"], "background": "#FFFFFF", "ratio": contrast_ratio(token["value"], "#FFFFFF"), "meets_4_5": contrast_ratio(token["value"], "#FFFFFF") >= 4.5} for token in colors if token["role"] in {"body_text", "accent"}],
        "text_contrast_failures": text_contrast_failures,
        "evidence_ids_validated": True,
        "evidence_ids": sorted({identifier for token in colors for identifier in token["evidence_ids"]} | {identifier for decision in decisions.values() for identifier in decision.evidence_ids}),
        "review_required": ["Check contrast in every rendered state and size", "Confirm color roles and supplied brand assets", "Review typography in target languages and browsers", "Validate layout and interaction behavior with users"],
    }
    return DesignSystem(
        strategy_signals=signals, strategy_unknowns=unknowns, visual_unknowns=visual_unknowns,
        color_tokens=colors, typography_roles=typography,
        layout_tokens=layout, component_patterns=components, interaction_patterns=interactions,
        visual_asset_guidance={"recommendation": profile["imagery"] if profile else "Use actual, authorized product/service imagery where available; otherwise use labeled illustration or neutral placeholders.", "direction": direction.imagery_approach, "avoid": ["fabricated testimonials or outcomes", "unverified product screens", "decorative assets that obscure task information"], "motion_3d": "No generated assets, paid APIs, or 3D dependency is required."},
        decisions=decisions, validation=validation,
    )
