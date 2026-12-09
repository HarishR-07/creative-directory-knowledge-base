from app.creative_engine.evidence import retrieve_evidence
from app.creative_engine.schemas import BrandProfile, CreativeBlueprint, CreativeBriefRequest, ProfileAttribute, validate_blueprint_evidence


def understand_brand(request: CreativeBriefRequest, db=None) -> BrandProfile:
    """Build a provenance-aware profile; design evidence never asserts brand facts."""
    brand = request.brand
    missing: list[str] = []
    attributes: list[ProfileAttribute] = []

    def add(attribute: str, value, *, inferred: bool = False, explanation: str | None = None):
        if value is None or value == [] or value == "":
            missing.append(attribute)
            attributes.append(ProfileAttribute(
                attribute=attribute, value=None, provenance="unknown", confidence="unknown",
                explanation="The brief and available brand-specific evidence do not establish this attribute.",
                missing_information=[attribute],
            ))
            return
        attributes.append(ProfileAttribute(
            attribute=attribute,
            value=value,
            provenance="system_inference" if inferred else "user_provided",
            confidence="low" if inferred else "high",
            explanation=explanation or ("A conservative interpretation of the supplied description; confirm with the user." if inferred else "Provided explicitly in the brand brief."),
        ))

    add("brand_name", brand.name)
    add("business_description", brand.business_description)
    add("industry", brand.industry)
    add("business_model", brand.business_model)
    add("products_services", brand.products_services)
    add("target_audience", brand.target_audience)
    add("market_positioning", brand.market_positioning)
    add("differentiators", brand.differentiators)
    add("business_goals", brand.objectives)
    add("desired_user_action", brand.desired_action)
    add("brand_constraints", brand.restrictions)
    if brand.preferences:
        add("brand_preferences", brand.preferences)
    add("visual_identity", brand.existing_visual_identity.model_dump(exclude_none=True) if brand.existing_visual_identity.model_dump(exclude_none=True) else None)

    personality = brand.brand_personality
    if personality:
        add("brand_personality", personality)
    else:
        description = brand.business_description.casefold()
        signals = {
            "playful": ("playful", "fun", "game", "children", "kids"),
            "craft-focused": ("handmade", "craft", "artisan", "craftsmanship"),
            "technical": ("engineering", "technical", "software", "technology"),
            "premium": ("luxury", "premium", "fine watch", "high-end"),
        }
        inferred = [label for label, words in signals.items() if any(word in description for word in words)]
        if inferred:
            add("brand_personality", inferred, inferred=True,
                explanation="Lexical cues in the user-provided description suggest these traits; they are hypotheses, not established brand attributes.")
        else:
            add("brand_personality", None)

    visual_colors = brand.existing_visual_identity.colors
    if visual_colors:
        add("brand_colors", visual_colors)
    else:
        add("brand_colors", None)

    evidence_result = retrieve_evidence(db, [brand.business_description, brand.industry or ""], limit_per_query=3) if db is not None else {"items": [], "retrieval_modes": []}
    design_knowledge = [
        {
            "evidence_id": item["knowledge_item_id"],
            "title": item["title"],
            "category": item["category"],
            "summary": item["summary"],
            "evidence_classification": item["evidence_classification"],
            "source_locator": item["source_locator"],
            "source": item["source"],
            "retrieval_mode": item["retrieval_mode"],
            "rank_score": item["rank_score"],
            "relationship": "general_design_knowledge",
            "limitations": ["This is general design knowledge, not evidence about this brand."],
        }
        for item in evidence_result["items"]
    ]
    questions = [f"What should we know about {attribute.replace('_', ' ')}?" for attribute in missing if attribute in {"industry", "business_model", "products_services", "target_audience", "market_positioning", "differentiators", "business_goals", "desired_user_action"}]
    return BrandProfile(
        attributes=attributes,
        design_knowledge=design_knowledge,
        missing_information=missing,
        assumptions=[f"{item.attribute}: {item.value}" for item in attributes if item.provenance == "unverified_assumption"],
        questions=questions,
        limitations=["No brand website or external source was fetched; source-supported brand facts are unavailable in this profile."],
    )


def build_blueprint_preview(request: CreativeBriefRequest, db) -> dict:
    """Create a transparent starter blueprint without invoking a paid model."""
    profile = understand_brand(request, db)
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
