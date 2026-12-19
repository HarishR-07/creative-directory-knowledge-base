from app.creative_engine.reasoning import generate_creative_directions
from app.creative_engine.schemas import (
    BlueprintColor,
    BlueprintQualityAssessment,
    BlueprintDecision,
    BlueprintPage,
    WebsiteBlueprintSection,
    BlueprintTypography,
    WebsiteBlueprint,
    WebsiteBlueprintRequest,
    WebsiteBlueprintResponse,
)
from app.creative_engine.strategy import derive_website_strategy
from app.creative_engine.design_system import build_design_system
from app.creative_engine.service import understand_brand
from app.creative_engine.industry_intelligence import business_model_kind, resolve_industry_plan
from app.intelligence.colors import contrast_ratio
from app.creative_engine.context_profiles import brief_profile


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
    strategy = derive_website_strategy(profile)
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
    if strategy.audience_emphasis.value.startswith("multiple"):
        home_sections[1] = home_sections[1].model_copy(update={
            "name": "Audience pathways",
            "purpose": "Route the stated audiences to relevant offers or use cases.",
            "user_problem": "Visitors with different roles need to identify the route relevant to them.",
            "key_message": f"Organize confirmed offers for: {audience}.",
            "rationale": "The supplied brief names multiple audiences; distinct routes are a planning response, not evidence of their exact needs.",
        })
    if strategy.content_need.value == "specialist workflow inspection and product depth":
        home_sections[1] = home_sections[1].model_copy(update={
            "name": "Focused workflow preview",
            "purpose": "Show how the supplied specialist workflows relate to the named product offers.",
            "user_problem": "Specialist visitors need to inspect relevant workflow structure before exploring details.",
            "rationale": "The supplied positioning and differentiators emphasize specialist workflow depth; show only confirmed product behavior.",
        })
    elif strategy.content_need.value == "routes across roles, use cases, or partner offers":
        home_sections[1] = home_sections[1].model_copy(update={
            "name": "Team use-case routes",
            "purpose": "Help visitors locate the stated team or partner use case relevant to their goal.",
            "user_problem": "Visitors across several roles need a route to relevant use cases and confirmed details.",
            "rationale": "The supplied brief identifies multiple roles or broad use cases; route by confirmed content without inventing capabilities.",
        })
    elif strategy.journey.value == "direct trial, enrollment, or purchase":
        home_sections[1] = home_sections[1].model_copy(update={
            "name": "Choose an offer",
            "purpose": "Help visitors compare the available offers before beginning the stated action.",
            "rationale": "The supplied action indicates direct trial, enrollment, or purchase; include comparison only for confirmed offers.",
        })
    elif strategy.journey.value == "considered evaluation followed by contact":
        home_sections[1] = home_sections[1].model_copy(update={
            "name": "Fit and evaluation",
            "purpose": "Help visitors assess scope and fit before contacting the business.",
            "rationale": "The stated action involves a request or consultation, so decision information should precede contact.",
        })
    home_sections[2] = home_sections[2].model_copy(update={
        "name": "Decision evidence",
        "purpose": strategy.proof_need.value,
        "rationale": "Evidence is a content requirement only; use approved or business-confirmed proof and omit unsupported claims.",
    })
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

        if plan["category"] == "b2b_technology":
            if strategy.content_need.value == "specialist workflow inspection and product depth":
                page_name, slug = "Specialist workflows", "/specialist-workflows"
                purpose = "Let the stated specialist audience inspect focused workflows and product structure."
                selected_sections = [("Focused workflows", "Show supplied core tasks and how the named offers relate."), ("Product structure", "Explain confirmed workflows, capabilities, and boundaries."), ("Product evaluation", "Describe only a real exploration, trial, or setup path.")]
            elif strategy.content_need.value == "routes across roles, use cases, or partner offers":
                page_name, slug = "Team use cases", "/team-use-cases"
                purpose = "Help visitors across stated roles compare use cases and confirmed product paths."
                selected_sections = [("Use cases by team", "Group supplied use cases by the stated audience roles."), ("Shared capabilities", "Explain confirmed capabilities and dependencies across teams."), ("Evaluation and adoption", "Show verified evaluation or onboarding steps only when supplied.")]
        elif plan["category"] == "education":
            if strategy.audience_emphasis.value.startswith("multiple"):
                if strategy.business_model.value == "multi-sided platform":
                    page_name, slug = "Programs and audience routes", "/programs-and-audiences"
                    selected_sections = [("Learning catalog", "Organize verified courses, credentials, and programs."), ("Routes by learner or organization", "Separate confirmed individual and organizational routes."), ("Credential requirements", "State provider, eligibility, and completion requirements only when verified.")]
                else:
                    page_name, slug = "Programs and learning paths", "/programs"
                    if any(word in audience_text for word in ("parent", "guardian")):
                        selected_sections = [("Programs and learner fit", "Show confirmed level, format, and intended learner group."), ("Family guidance", "Explain family involvement only when confirmed."), ("Enrollment and support", "State verified eligibility, schedules, and support details.")]
                    else:
                        selected_sections = [("Learning paths", "Organize verified formats and subjects for the stated learners."), ("Course structure", "Clarify lesson sequence and format only when supplied."), ("Getting started", "Explain the confirmed next step and support options.")]
            else:
                page_name, slug = "Learning experience", "/learning-experience"
                selected_sections = [("Start learning", "Explain the first confirmed learning task or lesson."), ("Learning format", "Show verified lesson format, sequence, and support."), ("Continue or explore", "Describe the actual next step without assuming outcomes.")]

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
                (["Use direct navigation to the relevant confirmed workflow."] if strategy.content_need.value == "specialist workflow inspection and product depth" else
                 ["Let visitors choose a team, program, or use-case route, then link to its confirmed details."] if strategy.audience_emphasis.value.startswith("multiple") else
                 ["Use clear links between an option and its relevant details."]), [action], "Keep the task and its key information in a single-column reading order on narrow screens.",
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

    model_text = _profile_text(profile, "business_model").casefold()
    audience_text = audience.casefold()
    product_text = offerings.casefold()
    if any(word in model_text for word in ("marketplace", "platform", "institutional", "catalog")) or strategy.audience_emphasis.value.startswith("multiple"):
        strategic_name, strategic_slug = "Audience and offer routes", "/audiences"
        strategic_purpose = "Help each stated audience find relevant offers, requirements, and next steps."
        strategic_sections = [("Routes by audience", f"Organize only the audiences stated in the brief: {audience}."), ("Offer and eligibility details", "Show verified scope, formats, access requirements, and terms beside the relevant route."), ("Next steps by route", f"Connect each route to the stated action: {action}.")]
    elif any(word in f"{model_text} {product_text}" for word in ("software", "saas", "subscription")):
        if strategy.content_need.value == "specialist workflow inspection and product depth":
            strategic_name, strategic_slug = "Specialist workflows", "/specialist-workflows"
            strategic_purpose = "Let the stated specialist audience inspect the focused workflows and product structure relevant to its work."
            strategic_sections = [("Focused workflows", "Show supplied core tasks and their relationship to the named product offers."), ("Product structure", "Explain confirmed objects, workflows, and boundaries without inventing capabilities."), ("Product evaluation", "Describe only a real exploration, trial, or setup path.")]
        elif strategy.content_need.value == "routes across roles, use cases, or partner offers":
            strategic_name, strategic_slug = "Team use cases", "/team-use-cases"
            strategic_purpose = "Help visitors across stated roles compare relevant use cases and confirmed product paths."
            strategic_sections = [("Use cases by team", "Group supplied use cases by the stated audience roles."), ("Shared capabilities", "Explain confirmed capabilities and dependencies across teams."), ("Evaluation and adoption", "Show verified evaluation, onboarding, or procurement steps only when supplied.")]
        else:
            strategic_name, strategic_slug = "Product workflows", "/workflows"
            strategic_purpose = "Let visitors inspect how the stated product or service supports their work before acting."
            strategic_sections = [("Core workflows", f"Explain supplied offers and tasks for {audience}."), ("Capabilities and boundaries", "Describe only capabilities and limitations confirmed by the business."), ("Evaluation and setup", "Explain a real trial, setup, or evaluation path only when supplied.")]
    elif any(word in f"{model_text} {product_text} {audience_text}" for word in ("learning", "course", "learner", "education", "credential", "student")):
        strategic_name, strategic_slug = "Learning options", "/learning-options"
        strategic_purpose = "Help learners or learning decision-makers compare the stated formats and next steps."
        strategic_sections = [("Learning formats", "Describe only the confirmed format, level, and schedule."), ("Programs and credentials", "List supplied programs, credentials, partners, and requirements only when verified."), ("Choose a next step", f"Connect the relevant option to: {action}.")]
    else:
        strategic_name = strategic_slug = None
    if strategic_name:
        pages.append(BlueprintPage(name=strategic_name, slug=strategic_slug, purpose=strategic_purpose,
            intended_audience=audience, primary_action=action, secondary_actions=["Return to the home page"],
            content_requirements=["Use supplied or approved facts only", "Keep unsupported details explicitly unconfirmed"],
            navigation_relationships=["Linked from the homepage section serving this audience or decision task"],
            sections=[section(title, purpose, f"The stated audience ({audience}) needs information to decide whether to {action}.",
                purpose, ["Confirmed offer information", "Clear unknowns and requirements"],
                direction.layout_principles[min(index, len(direction.layout_principles) - 1)],
                direction.visual_philosophy, [],
                (["Use direct navigation to the relevant confirmed workflow."] if strategy.content_need.value == "specialist workflow inspection and product depth" else
                 ["Let visitors choose a team or use-case route, then link to its confirmed details."] if strategy.content_need.value == "routes across roles, use cases, or partner offers" else
                 ["Use clear links between the option and its relevant details."]), [action],
                "Keep each decision task readable and operable in a single-column mobile flow.",
                f"Chosen because the strategy indicates {strategy.business_model.value} and {strategy.audience_emphasis.value}; verify content with the business owner.",
                layout_ids + ux_ids, sorted(evidence_ids), ["Confirm details, policies, and route ownership before production."])
                for index, (title, purpose) in enumerate(strategic_sections)]))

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
    if set(blueprint.design_system.validation.get("evidence_ids", [])) - evidence_ids:
        raise ValueError("Design system references evidence outside the supplied evidence pack")
    if any(set(decision.evidence_ids) - evidence_ids for decision in blueprint.design_system.decisions.values()):
        raise ValueError("Design system decision references evidence outside the supplied evidence pack")
    if blueprint.design_system.schema_version != "design_system.v1":
        raise ValueError("Unsupported design-system schema version")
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


def build_website_blueprint(request: WebsiteBlueprintRequest, db, *, design_policy="m21") -> WebsiteBlueprintResponse:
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
    direct = {item.evidence_id: item for item in evidence
              if item.review_status == "approved" and item.relationship == "directly_relevant_design_guidance"}
    def directly_supported(decision):
        return any(identifier in direct and any(
            link.get("retrieval_intent") == decision.category and
            link.get("relationship") == "directly_relevant_design_guidance"
            for link in direct[identifier].decision_relevance) for identifier in decision.evidence_ids)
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
            origin="knowledge_supported" if directly_supported(decision) else "system_interpretation",
            assumptions=decision.assumptions,
            alternatives=decision.tradeoffs,
        )
        for decision in selected.decisions
    ]
    strategy = derive_website_strategy(profile)
    design_system = build_design_system(request.brand, strategy, selected, evidence, constraints,
                                        contextual=design_policy != "m14")
    colors = []
    # Preserve the legacy color_system contract: a supplied brand color is
    # presented first as the primary color, while design_system keeps its
    # semantic token order and roles.
    legacy_color_tokens = list(design_system.color_tokens)
    if request.brand.existing_visual_identity.colors:
        legacy_color_tokens.sort(key=lambda token: token.origin != "user_provided")
    for token in legacy_color_tokens:
        supplied_primary = token.origin == "user_provided"
        legacy_role = "primary" if supplied_primary else token.role
        legacy_name = "Brand color" if supplied_primary else token.name.replace("_", " ").title()
        checks = []
        if legacy_role in {"body_text", "accent", "primary"}:
            ratio = round(contrast_ratio(token.value, "#FFFFFF"), 2)
            checks.append({"foreground": token.value, "background": "#FFFFFF", "ratio": ratio, "note": "Pairwise ratio only; actual size, use and applicable criterion must be checked."})
        colors.append(BlueprintColor(
            name=legacy_name, hex_value=token.value, role=legacy_role,
            provenance="user_provided" if token.origin == "user_provided" else "proposal",
            usage=f"Semantic token for {token.role}; validate against each real component state.",
            rationale=token.rationale, contrast_checks=checks,
        ))
    typography = [BlueprintTypography(
        family=item.family, role=item.role.title(), weight=str(item.weight),
        fallbacks=item.fallbacks, usage=f"Responsive role sizes: {item.size_px}; line height {item.line_height}.",
        rationale=f"Direction: {selected.typography_strategy}", licensing_status=item.licensing,
    ) for item in design_system.typography_roles]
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
        color_system=colors, typography_system=typography, design_system=design_system, pages=pages,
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
    typography = None
    if request.typography_intelligence is not None:
        from app.creative_engine.typography import project_blueprint_typography, request_from_brief, request_typography
        try:
            typography_request = request_from_brief(request.brand, request.typography_intelligence)
        except ValueError:
            raise BlueprintInputMismatch("Brief context exceeds the typography request constraints") from None
        typography = request_typography(db, typography_request)
        project_blueprint_typography(blueprint, typography)
    visual = None
    if request.visual_intelligence is not None:
        from app.visual_intelligence.direction import recommend_direction
        visual_request = request.visual_intelligence.model_copy(deep=True)
        context = visual_request.context
        for field, value in (("business_category", request.brand.industry),
                             ("business_description", request.brand.business_description),
                             ("audience", request.brand.target_audience),
                             ("personality", request.brand.brand_personality)):
            current = getattr(context, field)
            if current and value and current != value:
                raise BlueprintInputMismatch("Visual context conflicts with the supplied brand brief")
            if not current and value:
                setattr(context, field, value)
        if request.brand.restrictions or request.constraints:
            context.restrictions.extend(request.brand.restrictions + request.constraints)
        if not visual_request.primary_conversion:
            visual_request.primary_conversion = request.brand.desired_action
        elif request.brand.desired_action and visual_request.primary_conversion != request.brand.desired_action:
            raise BlueprintInputMismatch("Visual conversion conflicts with the supplied brand brief")
        supplied_colours = {c.upper() for c in request.brand.existing_visual_identity.colors}
        if visual_request.existing_colours and not supplied_colours <= {c.upper() for c in visual_request.existing_colours}:
            raise BlueprintInputMismatch("Visual colours conflict with the supplied brand identity")
        if not visual_request.existing_colours:
            visual_request.existing_colours = request.brand.existing_visual_identity.colors
        visual = recommend_direction(db, visual_request)
        if visual.selected:
            blueprint.visual_strategy["visual_intelligence_reference"] = visual.selected.id
    _validate_blueprint(blueprint, evidence_ids, selected.direction_id, selected)
    unsupported = [d.decision_id for d in decisions if d.origin != "knowledge_supported"]
    supported_count = len(decisions) - len(unsupported)
    quality = BlueprintQualityAssessment(
        status=("insufficient_knowledge" if not decisions else "evidence_backed" if not unsupported
                else "provisional" if supported_count or brief_profile(request.brand) else "generic_fallback"),
        decision_count=len(decisions), directly_supported_count=supported_count,
        unsupported_decisions=unsupported,
        limitations=["Direct topical retrieval is not claim-level verification. Review each decision against its source.",
                     "Interpretations and proposals require design and asset review."])
    return WebsiteBlueprintResponse(brand_profile=profile, selected_direction=selected, evidence=evidence,
                                    blueprint=blueprint, typography_intelligence=typography, visual_intelligence=visual,
                                    quality_assessment=quality)
