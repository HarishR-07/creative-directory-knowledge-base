from app.creative_engine.providers import LLMProvider, MockLLMProvider
from app.creative_engine.evidence import retrieve_evidence
from app.creative_engine.schemas import BrandProfile, CreativeBlueprint, CreativeBriefRequest, validate_blueprint_evidence


def understand_brand(request: CreativeBriefRequest, provider: LLMProvider | None = None) -> BrandProfile:
    selected = provider or MockLLMProvider()
    result = selected.generate_structured(
        "brand_profile.v1",
        {"brand": request.brand.model_dump(mode="json"), "locale": request.locale},
    )
    return BrandProfile.model_validate(result.payload)


def build_blueprint_preview(request: CreativeBriefRequest, db) -> dict:
    """Create a transparent starter blueprint without invoking a paid model."""
    profile = understand_brand(request)
    brand = request.brand
    industry_terms = " ".join(brand.products_services)
    evidence = retrieve_evidence(db, [
        f"{brand.business_description} {industry_terms} design",
        "accessibility responsive navigation",
        "performance interaction motion reduced motion",
    ], limit_per_query=3)
    source_ids = {item["knowledge_item_id"] for item in evidence["items"]}

    def decision(text: str, rationale: str, avoid: list[str] | None = None) -> dict:
        return {
            "decision": text,
            "rationale": rationale,
            "evidence_ids": [],
            "origin": "interpretation",
            "constraints_considered": ["Accessibility", "Mobile experience", "Performance", "Implementation complexity"],
            "alternatives_or_avoid": avoid or [],
        }

    audience = ", ".join(brand.target_audience) or "the intended audience (to be confirmed)"
    objective = ", ".join(brand.objectives) or "a primary business objective (to be confirmed)"
    action = brand.desired_action or "a clear next step selected after the business objective is confirmed"
    sections = [
        {"title": "Hero", "purpose": "Explain the offer and its value to the intended audience.", "content_direction": brand.business_description, "interactions": [], "responsive_notes": ["Keep the primary message and action visible on narrow screens."], "accessibility_notes": ["Use semantic headings and a keyboard-operable primary action."], "evidence_ids": []},
        {"title": "Services or products", "purpose": "Make the offer easy to understand and compare.", "content_direction": "; ".join(brand.products_services) or "Confirm the priority offers before writing detailed copy.", "interactions": [], "responsive_notes": ["Stack cards in a single column on narrow screens."], "accessibility_notes": ["Do not rely on visual position or color alone to distinguish offerings."], "evidence_ids": []},
        {"title": "Proof and outcomes", "purpose": "Build confidence with verifiable evidence supplied by the business.", "content_direction": "Use confirmed testimonials, case studies, credentials, or omit unsupported claims.", "interactions": [], "responsive_notes": ["Prioritize concise proof points on mobile."], "accessibility_notes": ["Provide text alternatives for meaningful visual proof."], "evidence_ids": []},
        {"title": "Next step", "purpose": "Help visitors take the desired action.", "content_direction": action, "interactions": [], "responsive_notes": ["Keep the action easy to reach without obscuring content."], "accessibility_notes": ["Use a descriptive accessible label and visible focus state."], "evidence_ids": []},
    ]
    blueprint = CreativeBlueprint.model_validate({
        "executive_concept": f"A focused digital experience for {brand.name}, built around {objective} and designed for {audience}. Validate the audience and objective before production design.",
        "brand_analysis": [decision(f"Audience: {audience}", "This is user-provided when present; otherwise it remains an explicit discovery item."), decision(f"Business: {brand.business_description}", "Uses the supplied description without adding unsupported business claims.")],
        "design_direction": [decision("Use a clear visual hierarchy that makes the offer and next action easy to understand.", "A restrained starting direction keeps attention on the business objective until brand personality and visual identity are confirmed.", ["Decorative effects that compete with the offer"])],
        "color_system": [decision("Derive a restrained palette from supplied brand colors; if none are supplied, select and validate colors during design review.", "No brand colors were invented; verify contrast for every text and control pairing.")],
        "typography": [decision("Choose a legible display and text pairing after confirming brand personality and licensing.", "The current brief does not establish a specific typeface or license.")],
        "pages": ["Home", "Services or products", "About", "Contact"],
        "navigation": decision("Use a compact header with links to the primary offer and contact/action.", "A short navigation supports clear orientation; confirm page priorities with the owner."),
        "homepage_sections": sections,
        "inner_page_concepts": [decision("Services or products page", "Organize confirmed offers with audience-relevant details and next steps."), decision("About page", "Explain verified background, values, and differentiators supplied by the business."), decision("Contact page", "Offer the desired action with clear expectations for what happens next.")],
        "ux_conversion": [decision(f"Make the primary action explicit: {action}.", "Connect the action to the supplied goal and avoid unsupported urgency or outcome promises.")],
        "content_direction": [decision("Use specific, plain-language copy grounded in confirmed product details and customer needs.", "The brief provides limited facts; request proof before making comparative or performance claims.")],
        "imagery_direction": [decision("Use original, licensed imagery that demonstrates the real offer and audience context.", "No brand assets were supplied for inspection; do not imitate competitor creative.")],
        "accessibility": ["Semantic headings and landmarks", "Keyboard operation and visible focus", "Text alternatives for informative images", "Contrast checks for text and controls", "Reduced-motion support when motion is added"],
        "responsive_behavior": ["Start with a narrow-screen layout", "Keep primary content and actions available without horizontal scrolling", "Use responsive image sizes and touch-friendly controls"],
        "technical_stack": [decision("Prefer the team's established, maintainable framework; defer a specific stack until requirements and team constraints are known.", "No framework requirement or delivery constraint appears in the brief.")],
        "performance": ["Optimize and correctly size images", "Avoid adding animation or 3D without a specific user or business benefit", "Keep essential content available without client-side effects"],
        "implementation_instructions": ["Confirm audience, objectives, visual identity, and proof points with the brand owner.", "Build semantic, responsive pages before adding optional motion.", "Measure accessibility and performance on representative mobile devices."],
        "master_prompt": f"Create a responsive website blueprint for {brand.name}. Use only these supplied facts: {brand.business_description}; products/services: {', '.join(brand.products_services) or 'not specified'}; audience: {audience}; objective: {objective}; desired action: {action}. Mark unknowns explicitly. Do not invent claims, credentials, or competitor-derived design. Prioritize accessibility, mobile usability, performance, and maintainability. Use reviewed evidence only when explicitly provided in the evidence list.",
    })
    validate_blueprint_evidence(blueprint, source_ids)
    return {"schema_version": blueprint.schema_version, "brand_profile": profile.model_dump(), "missing_information": profile.missing_information, "assumptions": profile.assumptions, "evidence": evidence["items"], "retrieval_modes": evidence["retrieval_modes"], "blueprint": blueprint.model_dump()}
