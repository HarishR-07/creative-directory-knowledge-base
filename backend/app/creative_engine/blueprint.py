from app.creative_engine.reasoning import generate_creative_directions
from app.creative_engine.schemas import (
    BlueprintColor,
    BlueprintDecision,
    BlueprintPage,
    WebsiteBlueprintSection,
    BlueprintTypography,
    WebsiteBlueprint,
    WebsiteBlueprintRequest,
    WebsiteBlueprintResponse,
)
from app.creative_engine.service import understand_brand
from app.creative_engine.industry_intelligence import business_model_kind, resolve_industry_plan
from app.intelligence.colors import contrast_ratio


class DirectionSelectionRequired(ValueError):
    pass


class BlueprintInputMismatch(ValueError):
    pass


def _profile_attribute(profile, name: str):
    return next((attribute for attribute in profile.attributes if attribute.attribute == name), None)


def _profile_text(profile, name: str, default: str = "") -> str:
    attribute = _profile_attribute(profile, name)
    if not attribute or attribute.value is None:
        return default
    return ", ".join(attribute.value) if isinstance(attribute.value, list) else str(attribute.value)


def _category_context(profile, direction) -> str:
    return " ".join([
        _profile_text(profile, "industry"), _profile_text(profile, "business_model"),
        _profile_text(profile, "products_services"), _profile_text(profile, "market_positioning"),
        direction.direction_id, direction.core_concept,
    ]).casefold()


def _section(name: str, purpose: str, problem: str, message: str, elements: list[str], composition: str,
             visual: str, imagery: list[str], interaction: list[str], actions: list[str], mobile: str,
             rationale: str, decision_ids: list[str], evidence_ids: list[str], assumptions: list[str]) -> WebsiteBlueprintSection:
    return WebsiteBlueprintSection(
        name=name, purpose=purpose, user_problem=problem, key_message=message,
        content_elements=elements, composition=composition, visual_treatment=visual,
        imagery_requirements=imagery, interaction_behavior=interaction, actions=actions,
        mobile_behavior=mobile,
        accessibility_requirements=["Use semantic heading order and landmarks.", "Ensure controls are keyboard operable with visible focus.", "Provide text alternatives for informative media."],
        evidence_ids=evidence_ids, rationale=rationale, assumptions=assumptions, decision_ids=decision_ids,
    )


def _plan_pages(profile, direction, evidence_ids: set[str], assumptions: list[str]) -> list[BlueprintPage]:
    context = _category_context(profile, direction)
    audience = _profile_text(profile, "target_audience", "Audience to be confirmed")
    action = _profile_text(profile, "desired_user_action", "Primary action to be confirmed")
    offerings = _profile_text(profile, "products_services", "Offer details to be supplied")
    goals = _profile_text(profile, "business_goals", "Business goal to be confirmed")
    ux_ids = [decision.decision_id for decision in direction.decisions if decision.category == "ux"]
    layout_ids = [decision.decision_id for decision in direction.decisions if decision.category == "layout"]
    evidence_by_decision = {decision.decision_id: set(decision.evidence_ids) for decision in direction.decisions}

    def section(*args):
        values = list(args)
        if len(values) == 14:
            values.append(assumptions)
        linked = sorted(set().union(*(evidence_by_decision.get(identifier, set()) for identifier in values[12])))
        values[13] = linked
        return _section(*values)

    home_sections = [
        section("Value proposition", "Orient the intended visitor and explain the supplied offer.", "Visitors need to understand relevance quickly.", f"Explain {offerings} for {audience}.", ["Verified offer summary", "Audience-relevant benefit supplied or approved by the business"], "Lead with one clear message and one primary action.", direction.visual_philosophy, ["Use original asset that accurately depicts the real offer; otherwise use a labeled placeholder."], [], [action], "Keep the message and action visible early without crowding.", "Implements the chosen direction while relying only on supplied offer facts.", layout_ids, sorted(evidence_ids)),
        section("Offer pathways", "Help visitors find the product, service or program that matches their task.", "Visitors may need to compare or understand multiple offers.", offerings, ["Offer name and confirmed description", "Eligibility, price or scope only when supplied"], "Group content by the user's decision task.", direction.layout_principles[0], [], ["Use links with descriptive labels."], [action], "Stack pathways in a readable order; avoid dense side-by-side comparisons.", "The brief lists the offer but does not substantiate detailed claims.", layout_ids + ux_ids, sorted(evidence_ids), ["Provide final offer descriptions and any verified pricing or scope."]),
        section("Proof and reassurance", "Answer relevant trust questions using verified business material.", "Visitors may need evidence before acting.", "Use approved proof supplied by the business; do not invent testimonials, credentials or results.", ["Verified case study, process details, policy or credentials if available"], "Place proof near the decision it supports.", "Use clear labels distinguishing verified evidence from explanatory copy.", ["Use only authorized, accurately contextual assets."], [], [], "Keep proof concise and accessible; omit if no verified material is available.", "Trust signals are requirements for content collection, not existing claims.", ux_ids, [], ["No testimonials or performance claims are supplied."]),
        section("Primary next step", "Let visitors take the requested business action.", "Visitors need a predictable next action and expectation.", action, ["Action label", "What happens after activation, once confirmed"], "Separate the primary action from secondary navigation.", direction.visual_philosophy, [], ["Provide a clear focus state and confirmation/error feedback."], [action], "Use a thumb-accessible control without a persistent overlay obscuring content.", f"Supports the stated goal: {goals}.", ux_ids, sorted(evidence_ids), ["Confirm fulfillment timing and post-action process."]),
    ]
    home = BlueprintPage(name="Home", slug="/", purpose=f"Introduce the offer and route visitors toward {goals}.", intended_audience=audience, primary_action=action, secondary_actions=["Explore relevant offer details"], content_requirements=["Verified value proposition", "Confirmed offer information", "Approved proof only"], navigation_relationships=["Links to the offer-specific page", "Links to the primary action"], sections=home_sections)
    pages = [home]

    industry = _profile_text(profile, "industry") or None
    description = _profile_text(profile, "business_description")
    model = _profile_text(profile, "business_model") or None
    plan = resolve_industry_plan(industry, description)
    model_kind = business_model_kind(model, description)
    if plan:
        page_name, slug, purpose = plan["page"]
        selected_sections = list(plan["sections"])
        audience_text = audience.casefold()
        # The supplied model/audience changes the actual information path, not
        # just the copy. These remain planning hypotheses until the owner confirms.
        if plan["category"] == "healthcare":
            if any(word in f"{model or ''} {description}".casefold() for word in ("hospital", "multi-specialty", "multispecialty")):
                page_name, slug = "Departments and locations", "/departments"
                purpose = "Help people navigate confirmed departments and facilities."
                selected_sections = [("Department directory", "Organize confirmed specialties and services."), ("Locations and access", "Provide verified entrances, hours and accessibility information."), ("Finding the right service", "Route visitors using confirmed service information without diagnosing.")]
            else:
                page_name = "Services and appointments"
                selected_sections = [("Care options", "Compare confirmed treatments and practical access information."), ("Preparing for a visit", "Explain clinic-confirmed appointment steps and required information."), ("Practice and clinicians", "Show biographies and credentials only after verification.")]
        elif plan["category"] == "education":
            if any(word in audience_text for word in ("parent", "guardian")):
                selected_sections = [("Programs and learner fit", "Show confirmed level, format and intended learner group."), ("Family guidance", "Explain parent or guardian involvement only when the provider confirms it."), ("Enrollment and support", "State verified eligibility, schedule and support details.")]
            elif any(word in f"{model or ''} {description}".casefold() for word in ("tutor", "live", "instructor-led", "classroom")):
                selected_sections = [("Live learning options", "Show confirmed class format, cohort and schedule."), ("Instructor and support", "Include confirmed instructor and learner-support details."), ("Enrollment and preparation", "Explain verified prerequisites and next steps.")]
            else:
                selected_sections = [("Self-paced programs", "Show curriculum, level and format only when supplied."), ("Course structure", "Clarify lesson sequence and time expectations when confirmed."), ("Enrollment requirements", "State eligibility and support details after confirmation.")]
        elif plan["category"] == "hospitality":
            if model_kind == "booking" or "restaurant" in f"{industry or ''} {description}".casefold():
                selected_sections = [("Menu and offerings", "Present current offerings and dietary information only when confirmed."), ("Reservations or ordering", "Explain the real reservation or ordering route."), ("Location and practical details", "Provide verified hours, access and location information.")]
        elif plan["category"] == "b2b_technology":
            if any(word in audience_text for word in ("developer", "engineer", "technical evaluator")):
                selected_sections = [("Technical workflow", "Explain verified system behavior and integration boundaries."), ("Documentation and compatibility", "List versions, integrations and requirements only when confirmed."), ("Evaluation setup", "Describe a real test environment or demo path if available.")]
            elif model_kind != "enterprise_sales":
                selected_sections = [("Product capabilities", "Describe only capabilities available in the supplied brief or approved evidence."), ("Use cases", "Connect confirmed functions to supplied buyer tasks."), ("Plans and onboarding", "Show pricing, trial and setup only when confirmed.")]
        elif plan["category"] == "real_estate":
            selected_sections = [("Search and filters", "Use only fields available in accurate listing data."), ("Property details", "Display verified price, status, dimensions and disclosures."), ("Viewing request", "Explain actual enquiry and viewing steps.")]
        elif plan["category"] == "subscription":
            selected_sections = [("Plans and inclusions", "Compare only confirmed pricing, cadence and inclusions."), ("Delivery or membership cycle", "Explain the actual recurring service."), ("Manage a plan", "State verified pause, renewal and cancellation terms.")]
        if plan["category"] == "nonprofit" and any(word in audience_text for word in ("donor", "funder", "grant")):
            selected_sections = [("Programs and scope", "Explain current work, geography and intended participants."), ("Funding and governance", "Provide budgets, governance and funding use only from approved material."), ("Impact evidence", "Present measured outcomes with dates, methods and source context.")]

        plan_decision_ids = layout_ids + ux_ids
        page_sections = []
        for index, (title, purpose_text) in enumerate(selected_sections):
            problem = f"The intended audience ({audience}) needs to {purpose_text[0].lower() + purpose_text[1:]}"
            page_sections.append(section(
                title, purpose_text, problem,
                "Use confirmed business information; mark unavailable details for owner review.",
                ["Business-confirmed content", "Clearly labeled unknowns where facts are missing"],
                direction.layout_principles[min(index, len(direction.layout_principles) - 1)],
                direction.visual_philosophy, ["Use only accurate, authorized assets; use a labeled placeholder when none are supplied."],
                [], [action], "Keep the task and its key information in a single-column reading order on narrow screens.",
                f"Provisional {plan['category'].replace('_', ' ')} planning hypothesis: {purpose_text} {plan['trust']}",
                plan_decision_ids, sorted(evidence_ids), ["Confirm this audience and content need with the business owner."],
            ))
        pages.append(BlueprintPage(
            name=page_name, slug=slug, purpose=purpose, intended_audience=audience,
            primary_action=action, secondary_actions=["Review related information"],
            content_requirements=["Use supplied or approved facts only", "Confirm missing operational details"],
            navigation_relationships=["Linked from the Home offer pathways", "Linked from primary navigation"],
            sections=page_sections,
        ))
        pages.append(BlueprintPage(
            name="Contact and next steps", slug="/contact",
            purpose=f"Complete the confirmed action: {action}.", intended_audience=audience,
            primary_action=action, secondary_actions=[f"Review {page_name.lower()}"],
            content_requirements=["Verified contact details", "Confirmed response or fulfillment expectations"],
            navigation_relationships=["Available from global navigation and the primary action"],
            sections=[section("Take the next step", "Collect only information required for the requested action.",
                "Visitors need to understand what happens when they act.", action,
                ["Confirmed required fields", "Privacy and completion-state information"],
                "Keep the action focused and make expectations visible before submission.", direction.visual_philosophy,
                [], ["Provide accessible validation and a clear completion state."], [action],
                "Use a single-column, touch-friendly flow with persistent labels.",
                "The action follows the supplied goal; form fields and service expectations remain unconfirmed.",
                ux_ids, sorted(evidence_ids), ["Confirm form fields, data handling and response time."]),],
        ))
        return pages

    if any(term in context for term in ("furniture", "watch", "coffee", "manufactur", "sensor", "product", "ecommerce", "retail")):
        title, slug, purpose = "Products and specifications", "/products", "Support product discovery, comparison and purchase or enquiry."
        page_sections = [
            section("Product range", "Organize verified products around customer selection needs.", "Visitors need to find a suitable item.", offerings, ["Product names and approved descriptions", "Verified dimensions, variants and availability when supplied"], "Use a scannable catalogue with product-specific detail paths.", direction.layout_principles[0], ["Product images must show the actual item or be marked illustrative."], ["Filters only when accurate product data supports them."], [action], "Use one-column cards and expose core selection information before opening detail.", "Product page structure follows the supplied product/business context.", layout_ids + ux_ids, sorted(evidence_ids), ["Product inventory and attributes need business confirmation."]),
            section("Product detail", "Answer the key questions needed for an informed product decision.", "Visitors need reliable details before conversion.", "Present verified specifications, materials, pricing and fulfillment only when supplied.", ["Specifications", "Variants", "Service/returns information if confirmed"], "Keep purchase action close to decision-critical information.", direction.visual_philosophy, ["Provide responsive product imagery with useful text alternatives."], ["Variant selection announces state changes accessibly."], [action], "Keep purchase action and key specifications in the reading flow.", "Avoids inventing product details and prevents decorative elements from hiding facts.", ux_ids, sorted(evidence_ids), ["Detailed product data and fulfillment policies are missing."]),
        ]
        pages.append(BlueprintPage(name=title, slug=slug, purpose=purpose, intended_audience=audience, primary_action=action, secondary_actions=["Compare products"], content_requirements=["Confirmed product catalog", "Verified specifications and policies"], navigation_relationships=["Linked from primary navigation and home offer pathways"], sections=page_sections))
    elif any(term in context for term in ("education", "learning", "training", "course", "school", "student")):
        pages.append(BlueprintPage(name="Programs and learning paths", slug="/programs", purpose="Help learners or decision-makers understand available learning options.", intended_audience=audience, primary_action=action, secondary_actions=["Review course requirements", "Ask a program question"], content_requirements=["Verified curriculum, age/level, schedule, accessibility and enrollment details"], navigation_relationships=["Linked from primary navigation and home learning pathways"], sections=[
            section("Learning options", "Explain the available programs and who each serves.", "Learners need to identify a suitable level and format.", offerings, ["Confirmed learning outcomes", "Level and format", "Requirements supplied by provider"], "Organize by learner goal and level, not decorative theme.", direction.layout_principles[0], [], ["Make progress and interactive states perceivable without animation."], [action], "Keep lesson summaries and action labels easy to scan.", "Reflects the stated education context; does not claim learning efficacy.", layout_ids + ux_ids, sorted(evidence_ids), ["Curriculum and evidence of outcomes require confirmation."]),
            section("How learning works", "Set accurate expectations for participation and support.", "Users need to know time, format and assistance before enrolling.", "Describe only the confirmed learning format and support model.", ["Schedule", "Instruction format", "Support and accessibility information"], "Use a concise sequence of steps with details available inline.", "Use diagrams only when they clarify the real process.", [], ["Expand/collapse controls expose state and remain keyboard operable."], [action], "Avoid long horizontal timelines; present steps vertically.", "Makes the path understandable without inventing outcomes.", ux_ids, sorted(evidence_ids), ["Delivery model and learner support are not fully supplied."]),
        ]))
    elif any(term in context for term in ("nonprofit", "conservation", "charity", "community", "advocacy")):
        pages.append(BlueprintPage(name="Work and impact", slug="/work", purpose="Explain confirmed activities and how people can participate.", intended_audience=audience, primary_action=action, secondary_actions=["Read project details"], content_requirements=["Verified projects, geography, outcomes and methodology"], navigation_relationships=["Linked from home and primary navigation"], sections=[
            section("Current work", "Show where and how the organization works.", "Visitors need to understand the actual activities.", "Describe confirmed programs and locations.", ["Project scope", "Current status", "Participation requirements"], "Separate current activity from future goals.", direction.visual_philosophy, ["Use consented and contextualized images only."], [], [action], "Use text labels with any map or chart.", "Avoid presenting aspirations as achieved results.", layout_ids, sorted(evidence_ids), ["Project facts and geographic scope need verification."]),
            section("Get involved", "Offer relevant ways to participate.", "Supporters need to understand actions and expectations.", action, ["Participation steps", "Eligibility", "Contact or sign-up details"], "Organize actions by commitment and audience.", direction.layout_principles[0], [], ["Forms explain required fields and errors."], [action], "Keep forms short and usable on touch devices.", "Follows the supplied participation goal.", ux_ids, sorted(evidence_ids), ["Confirm available participation routes."]),
        ]))
    else:
        pages.append(BlueprintPage(name="Services", slug="/services", purpose="Explain the supplied service and help visitors decide whether to enquire.", intended_audience=audience, primary_action=action, secondary_actions=["Review service scope"], content_requirements=["Verified scope, process, eligibility and pricing only when supplied"], navigation_relationships=["Linked from home offer pathways and primary navigation"], sections=[
            section("Service scope", "Explain what the service includes and excludes.", "Visitors need to determine fit before contacting the business.", offerings, ["Confirmed scope", "Process", "Eligibility or service area"], "Group information by customer task and decision order.", direction.visual_philosophy, [], [], [action], "Use short sections and clear labels on small screens.", "Makes the supplied offer actionable without adding unsupported claims.", layout_ids, sorted(evidence_ids), ["Service boundaries and pricing are not supplied."]),
            section("Enquiry preparation", "Help visitors understand what information is needed to proceed.", "A vague enquiry process can create friction.", "Explain the next step after contact once confirmed.", ["Contact method", "Expected response process when verified"], "Place the enquiry action after enough scope information.", direction.visual_philosophy, [], ["Show field-level errors and submission confirmation."], [action], "Use a single-column form with appropriate input types.", "Supports the user action while leaving service expectations as a placeholder.", ux_ids, sorted(evidence_ids), ["Response time and intake requirements need confirmation."]),
        ]))

    pages.append(BlueprintPage(name="Contact and next steps", slug="/contact", purpose="Complete the requested action or route the visitor to an appropriate contact method.", intended_audience=audience, primary_action=action, secondary_actions=["Return to the relevant offer"], content_requirements=["Verified contact details, service area and response expectations"], navigation_relationships=["Available from global primary action and footer"], sections=[
        section("Contact action", "Collect only information needed for the requested action.", "Visitors need a clear, accessible way to proceed.", action, ["Required contact fields confirmed by the business", "Privacy notice and success state"], "Show minimal fields first; add conditional questions only if justified.", "Keep the form visually calm and clearly labeled.", [], ["Associate labels and errors programmatically; announce confirmation."], [action], "Use full-width controls and avoid multi-column form layouts.", "Implements the requested user action; data fields remain placeholders until defined.", ux_ids, sorted(evidence_ids), ["Contact details, retention notice and response process are not supplied."]),
    ]))
    return pages


def _validate_blueprint(blueprint: WebsiteBlueprint, evidence_ids: set[str], selected_direction_id: str, selected_direction=None):
    decision_ids = {decision.decision_id for decision in blueprint.decisions}
    if not blueprint.pages or any(not page.purpose or not page.sections for page in blueprint.pages):
        raise ValueError("Every blueprint page must have a purpose and sections")
    slugs = [page.slug.rstrip("/") or "/" for page in blueprint.pages]
    if len(slugs) != len(set(slugs)):
        raise ValueError("Blueprint page slugs must be unique")
    if blueprint.visual_strategy.get("selected_direction_id") != selected_direction_id:
        raise ValueError("Blueprint visual strategy does not match the selected direction")
    if selected_direction is not None and not any(
        section.visual_treatment == selected_direction.visual_philosophy
        for page in blueprint.pages for section in page.sections
    ):
        raise ValueError("Blueprint sections do not carry the selected direction's visual philosophy")
    if selected_direction is not None and (
        blueprint.visual_strategy.get("hierarchy") != selected_direction.layout_principles
        or blueprint.visual_strategy.get("layout") != selected_direction.layout_principles
    ):
        raise ValueError("Blueprint visual hierarchy does not match the selected direction's layout principles")
    for page in blueprint.pages:
        for section in page.sections:
            if not section.purpose or not section.rationale:
                raise ValueError("Every page section must explain its purpose and rationale")
            if set(section.evidence_ids) - evidence_ids:
                raise ValueError("Section references evidence outside the supplied evidence pack")
            if set(section.decision_ids) - decision_ids:
                raise ValueError("Section references a missing blueprint decision")
            if not section.mobile_behavior or not section.accessibility_requirements:
                raise ValueError("Every section requires responsive and accessibility guidance")
    for decision in blueprint.decisions:
        if decision.direction_id != selected_direction_id:
            raise ValueError("Blueprint decision conflicts with the selected creative direction")
        if set(decision.evidence_ids) - evidence_ids:
            raise ValueError("Decision references evidence outside the supplied evidence pack")


def build_website_blueprint(request: WebsiteBlueprintRequest, db) -> WebsiteBlueprintResponse:
    profile = understand_brand(
        type("BriefRequest", (), {"brand": request.brand, "locale": "en"})(), db
    )
    if request.brand_profile is not None:
        supplied = request.brand_profile.model_dump(exclude={"design_knowledge"})
        actual = profile.model_dump(exclude={"design_knowledge"})
        if supplied != actual:
            raise BlueprintInputMismatch("The supplied brand profile does not match the submitted brief")

    directions_response = generate_creative_directions(profile, db)
    if request.available_directions is not None:
        expected = {direction.direction_id: direction.model_dump() for direction in directions_response.directions}
        if any(expected.get(direction.direction_id) != direction.model_dump() for direction in request.available_directions):
            raise BlueprintInputMismatch("Supplied directions do not match the current deterministic reasoning output")

    selected_id = request.selected_direction_id or directions_response.comparison.recommended_direction_id
    if not selected_id:
        raise DirectionSelectionRequired("Select a creative direction before generating a blueprint")
    if request.available_directions is not None:
        selected = next((direction for direction in request.available_directions if direction.direction_id == selected_id), None)
    else:
        selected = next((direction for direction in directions_response.directions if direction.direction_id == selected_id), None)
    if selected is None:
        raise BlueprintInputMismatch("Selected direction is not available for this brief")

    constraints = request.constraints + request.brand.restrictions
    no_motion = any("no motion" in constraint.casefold() or "no animation" in constraint.casefold() or "avoid animation" in constraint.casefold() for constraint in constraints)
    evidence = directions_response.evidence
    evidence_ids = {item.evidence_id for item in evidence}
    unresolved = list(dict.fromkeys(profile.missing_information + selected.unresolved_questions))
    assumptions = [attribute.attribute for attribute in profile.attributes if attribute.provenance in {"system_inference", "unverified_assumption"}]
    decisions = [
        BlueprintDecision(
            decision_id=decision.decision_id,
            recommendation=decision.recommendation,
            rationale=decision.reasoning,
            related_profile_attributes=decision.related_profile_attributes,
            direction_id=selected.direction_id,
            evidence_ids=decision.evidence_ids,
            origin="knowledge_supported" if decision.evidence_ids else "system_interpretation",
            assumptions=decision.assumptions,
            alternatives=decision.tradeoffs,
        )
        for decision in selected.decisions
    ]
    supplied_colors = request.brand.existing_visual_identity.colors
    color_values = [
        ("Brand color", supplied_colors[0], "primary", "user_provided", "User-supplied brand color; confirm its semantic role."),
        ("Page background", "#FFFFFF", "background", "proposal", "Neutral proposal to support content legibility; not an existing brand color."),
        ("Body text", "#202124", "body_text", "proposal", "Dark neutral proposal; verify each actual text/background pairing."),
        ("Accent", "#315B68", "accent", "proposal", "Provisional accent proposal; replace or confirm during brand review."),
    ] if supplied_colors else [
        ("Page background", "#FFFFFF", "background", "proposal", "Neutral proposal to support content legibility; not an existing brand color."),
        ("Body text", "#202124", "body_text", "proposal", "Dark neutral proposal; verify each actual text/background pairing."),
        ("Primary accent", "#315B68", "primary", "proposal", "Provisional design proposal; not an asserted brand color."),
        ("Secondary accent", "#8A5B3D", "secondary", "proposal", "Optional supporting accent proposal; confirm against brand positioning."),
    ]
    colors = []
    for name, hex_value, role, provenance, rationale in color_values:
        checks = []
        if role in {"body_text", "primary", "accent", "secondary"}:
            ratio = round(contrast_ratio(hex_value, "#FFFFFF"), 2)
            checks.append({"foreground": hex_value, "background": "#FFFFFF", "ratio": ratio, "note": "Pairwise ratio only; actual size, use and applicable criterion must be checked."})
        colors.append(BlueprintColor(name=name, hex_value=hex_value, role=role, provenance=provenance, usage="Proposed semantic token; validate against actual component states.", rationale=rationale, contrast_checks=checks))

    typography = [
        BlueprintTypography(family="Georgia", role="Display headings", weight="Regular or bold as hierarchy requires", fallbacks=["serif"], usage="Use selectively for the chosen direction's display hierarchy.", rationale=selected.visual_philosophy, licensing_status="Verify availability, embedding rights and project licensing before production."),
        BlueprintTypography(family="Arial", role="Body and interface text", weight="Regular and bold", fallbacks=["Helvetica", "sans-serif"], usage="Use for labels, body copy and controls where familiar legibility is preferred.", rationale="Readable baseline proposal; test actual language, size and rendering.", licensing_status="Verify availability and platform rendering; no commercial licensing claim is made."),
    ]
    pages = _plan_pages(profile, selected, evidence_ids, unresolved)
    motion = [] if no_motion else selected.motion_recommendations
    motion_report = {
        "recommendations": motion,
        "purpose": "Only use motion when it clarifies a real state or task; this prototype has no motion testing.",
        "mobile": "Keep behavior lightweight and operable without hover.",
        "reduced_motion": "Honor reduced-motion preference and provide equivalent static information.",
        "performance": "Avoid large animation libraries or 3D unless a measured need justifies them.",
        "constraint_applied": "Motion recommendations removed due to supplied restriction." if no_motion else None,
    }
    decision_ids = [decision.decision_id for decision in decisions]
    missing = list(dict.fromkeys(unresolved + ["Verified testimonials, certifications and outcome data" if not any("testimonial" in attribute for attribute in profile.attributes) else ""]))
    missing = [item for item in missing if item]
    gaps = directions_response.comparison.knowledge_gaps
    industry_plan = resolve_industry_plan(
        _profile_text(profile, "industry") or None,
        description=_profile_text(profile, "business_description"),
    )
    model_plan = business_model_kind(
        _profile_text(profile, "business_model") or None,
        _profile_text(profile, "business_description"),
    )
    blueprint = WebsiteBlueprint(
        executive_summary={
            "brand_name": request.brand.name,
            "brand_understanding": [{"attribute": attribute.attribute, "value": attribute.value, "provenance": attribute.provenance, "confidence": attribute.confidence} for attribute in profile.attributes if attribute.value is not None],
            "selected_direction": selected.name, "selected_direction_id": selected.direction_id,
            "website_purpose": _profile_text(profile, "business_goals", "To be confirmed"),
            "primary_audience": _profile_text(profile, "target_audience", "To be confirmed"),
            "business_goals": _profile_text(profile, "business_goals", "To be confirmed"),
            "main_user_actions": [_profile_text(profile, "desired_user_action", "To be confirmed")],
            "core_concept": selected.core_concept, "design_rationale": selected.rationale,
            "additional_instructions": request.additional_instructions,
            "user_preferences": request.preferences + request.brand.preferences,
            "constraints": request.constraints + request.brand.restrictions,
        },
        visual_strategy={"selected_direction_id": selected.direction_id, "selected_direction_name": selected.name, "personality": _profile_text(profile, "brand_personality", "Unknown; confirm with the brand owner"), "philosophy": selected.visual_philosophy, "hierarchy": selected.layout_principles, "colour": selected.colour_strategy, "typography": selected.typography_strategy, "layout": selected.layout_principles, "imagery": selected.imagery_approach, "motifs": "No brand-specific motif is asserted; propose only after reviewing supplied assets."},
        color_system=colors, typography_system=typography, pages=pages,
        header_navigation={"structure": [page.name for page in pages], "desktop_behavior": "Persistent, non-sticky header by default; confirm long-page needs before making sticky.", "mobile_behavior": "Compact menu button with accessible name, expanded state and keyboard operation.", "sticky": False, "primary_action": _profile_text(profile, "desired_user_action", "To be confirmed"), "accessibility": ["Use a navigation landmark", "Expose menu state and focus behavior"]},
        footer={"content": ["Verified business contact details", "Relevant policy links supplied by the business", "Page navigation"], "organization": "Group contact, navigation and policy links; omit unavailable facts rather than inserting placeholders as claims."},
        ux_conversion_strategy={"journeys": [{"audience": _profile_text(profile, "target_audience", "Audience to be confirmed"), "steps": ["Understand offer", "Review relevant details", _profile_text(profile, "desired_user_action", "Choose an action")]}], "goal": _profile_text(profile, "business_goals", "To be confirmed"), "trust": "Use only verified proof supplied by the business.", "forms": "Collect only fields required for the selected action; exact fields require business input.", "friction": ["Audience and offer details may be incomplete", "Response expectations are unknown"]},
        content_storytelling={"narrative": "Connect the supplied offer to user needs without adding unsupported history or outcomes.", "messaging_hierarchy": ["Offer", "Audience relevance", "Verified differentiators", "Action"], "tone": _profile_text(profile, "brand_personality", "To be confirmed"), "copy_direction": "Use plain, specific copy grounded in supplied facts.", "illustrative_copy": "No factual sample marketing claims generated.", "content_gaps": missing},
        imagery_visual_assets={"photography": "Original imagery of actual products, services or people, licensed and verified by the business.", "illustration": "Use only when it supports the selected direction and audience needs.", "icons": "Consistent simple icons with text labels where meaning matters.", "motifs": "No unsupported heritage, customer or impact story.", "required_assets": ["Approved logo files if available", "Verified product/service imagery", "Final copy and proof assets"], "aspect_ratios": "Choose per component after asset inventory; avoid cropping meaningful content."},
        motion_interaction_3d=motion_report,
        responsive_behavior={"mobile": "Single-column task flow; retain key actions and decision data.", "tablet": "Introduce two-column composition only where content comparison remains legible.", "desktop": "Use selected direction's page hierarchy with readable line lengths.", "wide_desktop": "Constrain content width and avoid stretching text or product detail.", "breakpoint_policy": "Choose breakpoints where content no longer fits; no fixed values specified without implementation context."},
        accessibility_performance={"semantic_structure": "Use landmarks, headings and native controls.", "keyboard": "All navigation, forms and interactive states operable with visible focus.", "contrast": "Use listed pair checks as starting data; assess each actual text/control state and applicable criterion.", "forms": "Associate labels/help/errors and announce status changes.", "alt_text": "Write contextual alternatives for meaningful images; empty alt for decorative assets.", "reduced_motion": motion_report["reduced_motion"], "images": "Use responsive formats and dimensions; lazy-load below-fold media where appropriate.", "loading": "Keep essential content and actions available without decorative effects.", "performance_sensitive": selected.technical_feasibility},
        technical_implementation={"framework": "Implementation-neutral; use the delivery team's supported stack after requirements review.", "tokens": ["Color roles", "Type scale", "Spacing scale", "Content width"], "shared_components": ["Header/navigation", "Action controls", "Form fields", "Footer"], "page_specific_components": ["Offer/product detail", "Evidence/proof block", "Action form; validate actual required fields"], "constraints": ["No URL ingestion", "No external service requirement", "Do not add motion/3D without a validated need"], "additional_instructions": request.additional_instructions},
        decisions=decisions,
        completeness={"completed_areas": ["Direction selection", "Page architecture", "Page and section purposes", "Responsive and accessibility guidance", "Traceable design decisions"], "missing_information": missing, "assumptions": assumptions, "evidence_gaps": gaps, "industry_planning": ({"category": industry_plan["category"], "classification_provenance": industry_plan["provenance"], "basis": "provisional heuristic, not verified industry evidence"} if industry_plan else {"category": None, "classification_provenance": "unknown", "basis": "industry not classified; request confirmation"}), "business_model_planning": {"category": model_plan, "basis": "heuristic from supplied brief; does not establish a verified business fact" if model_plan else "business model not classified; request confirmation"}, "direction_consistency": {"status": "checked", "selected_direction_id": selected.direction_id, "basis": "Selected direction drives visual, layout, typography and section composition fields."}, "human_review_required": ["Confirm brand identity and proposed colors", "Verify font availability/licensing", "Supply factual proof and final content", "Review page hierarchy and conversion path", "Check implemented contrast and accessibility", "Confirm provisional industry and business-model assumptions"]},
    )
    _validate_blueprint(blueprint, evidence_ids, selected.direction_id, selected)
    return WebsiteBlueprintResponse(brand_profile=profile, selected_direction=selected, evidence=evidence, blueprint=blueprint)
