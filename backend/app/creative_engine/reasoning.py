import re

from sqlalchemy import select

from app.creative_engine.evidence import assess_evidence_relevance, rank_relevant_evidence, retrieve_evidence
from app.creative_engine.industry_intelligence import business_model_kind, classify_industry, resolve_industry_plan
from app.models import IndustryProfile, KnowledgeItem, Source
from app.creative_engine.schemas import (
    CreativeDecisionObject,
    CreativeDirection,
    CreativeDirectionsResponse,
    DirectionComparison,
)
from app.creative_engine.strategy import derive_website_strategy

STOP_WORDS = {"about", "after", "also", "and", "are", "audience", "brand", "for", "from", "into", "its", "that", "the", "their", "this", "with"}


def _tokens(value: str) -> set[str]:
    return {word for word in re.findall(r"[a-z0-9]+", value.casefold()) if len(word) > 3 and word not in STOP_WORDS}


def _profile_value(profile, name: str):
    attribute = next((item for item in profile.attributes if item.attribute == name), None)
    return attribute if attribute and attribute.value else None


def _as_text(attribute) -> str:
    if attribute is None:
        return ""
    return " ".join(attribute.value) if isinstance(attribute.value, list) else str(attribute.value)


def _trusted_context(profile) -> tuple[str, list[str], bool]:
    parts = []
    related = []
    uncertainty = False
    for attribute in profile.attributes:
        if attribute.value is None:
            uncertainty = True
        elif attribute.provenance in {"user_provided", "system_inference"}:
            parts.append(_as_text(attribute).casefold())
            related.append(attribute.attribute)
            uncertainty = uncertainty or attribute.provenance != "user_provided"
        else:
            uncertainty = True
    return " ".join(parts), related, uncertainty


def _profile_conflicts(profile) -> list[str]:
    preferences = _as_text(_profile_value(profile, "brand_preferences"))
    constraints = _as_text(_profile_value(profile, "brand_constraints"))
    preferred_terms = _tokens(preferences)
    restricted_terms = _tokens(constraints)
    negative = {"no", "avoid", "never", "without", "prohibit", "not"}
    if preferred_terms & restricted_terms and any(word in constraints.casefold().split() for word in negative):
        shared = ", ".join(sorted(preferred_terms & restricted_terms))
        return [f"Brief preference and restriction may conflict around: {shared}. Please clarify."]
    return []


def _build_candidates(profile):
    context, _, _ = _trusted_context(profile)
    position = _as_text(_profile_value(profile, "market_positioning")).casefold()
    personality = _as_text(_profile_value(profile, "brand_personality")).casefold()
    goals = _as_text(_profile_value(profile, "business_goals")).casefold()
    preferences = _as_text(_profile_value(profile, "brand_constraints")).casefold()
    context = " ".join((context, position, personality, goals, preferences))
    industry = _as_text(_profile_value(profile, "industry")) or None
    description = _as_text(_profile_value(profile, "business_description"))
    plan = resolve_industry_plan(industry, description)
    if plan and plan["category"] not in {"premium_products", "education", "nonprofit"}:
        pairs = {
            "healthcare": (("care-pathway", "Calm care pathway", "Make access, service information and preparation clear before a patient takes action.", "A calm, legible service system with clear boundaries and no unsupported clinical authority.", ["Care options before appointment details", "Practical access information beside the relevant service"], "Help patients understand where to go and what is confirmed before booking."),
                           ("clinic-navigation", "Clinic navigation", "Reduce uncertainty by organizing services, locations and next steps around patient tasks.", "A structured directory with strong wayfinding and predictable service labels.", ["Route by confirmed service or location", "Keep contact and appointment routes visible"], "Support task completion and service navigation without implying medical outcomes.")),
            "hospitality": (("place-led-experience", "Place-led experience", "Introduce the setting and offering, then make practical visit planning easy.", "Use atmospheric pacing only when real, authorized imagery supports it.", ["Experience and current offer before practical visit details", "Reservations remain easy to find"], "Let visitors judge whether the experience fits, then plan a visit."),
                            ("quick-service", "Quick-service clarity", "Help visitors make a fast choice and complete an order or visit task.", "A compact, high-clarity menu and action hierarchy with minimal decorative delay.", ["Current menu and availability first", "Ordering, pickup or location details near the choice"], "Optimize for scanning and completion while confirming which transaction paths exist.")),
            "b2b_technology": (("product-system", "Product system", "Explain product workflows and technical fit for an informed evaluation.", "A structured capability system with diagrams only for real or explicitly illustrative workflows.", ["Problem and workflow before capability detail", "Technical proof beside the relevant claim"], "Support technical evaluators with clear documentation and verified capabilities."),
                               ("buyer-outcomes", "Buyer decision support", "Help buying groups assess use cases, implementation effort and next steps.", "An audience-led hierarchy with concise use cases and clear commercial paths.", ["Buyer role and use-case routes", "Evaluation, security and procurement information only when supplied"], "Support decision-makers without inventing ROI, certifications or integrations.")),
            "professional_services": (("method-led-expertise", "Method-led expertise", "Make service scope and working method inspectable before an enquiry.", "A clear progression from problem fit to method, scope and consultation.", ["Service boundaries before credentials", "Explain actual engagement stages"], "Help prospective clients understand fit and expected collaboration."),
                                       ("expertise-led", "Expertise-led navigation", "Route distinct professional audiences to the relevant expertise and confirmed proof.", "A modular information architecture with evidence adjacent to each expertise claim.", ["Organize by service area and audience need", "Use case studies only when verified"], "Make expertise easy to assess without unsupported authority claims.")),
            "real_estate": (("property-discovery", "Property discovery", "Let visitors search and compare available properties by their own criteria.", "A functional discovery interface that prioritizes accurate listing data.", ["Search and filtering before editorial content", "Status and key details remain visible"], "Support comparison and viewing requests using current listing information."),
                            ("place-and-property", "Place and property story", "Help visitors understand property context and details before arranging a viewing.", "Editorial property detail balanced with precise, scannable facts.", ["Property specifics alongside location context", "Verified disclosures near relevant decisions"], "Support considered evaluation without inventing amenity or neighborhood claims.")),
            "creative_studio": (("work-led-portfolio", "Work-led portfolio", "Let prospective clients inspect relevant work and the studio's actual role.", "An image-led portfolio with project context and authorship clearly stated.", ["Selected work before studio narrative", "Services and contact route linked to relevant projects"], "Demonstrate capabilities through authorized work, not generic self-description."),
                                ("process-led-studio", "Process-led studio", "Explain how collaboration moves from brief to deliverable.", "A process and capability system with portfolio evidence used selectively.", ["Working approach and responsibilities first", "Examples support, but do not replace, service explanation"], "Help clients judge collaboration fit and practical next steps.")),
            "local_service": (("local-task-completion", "Local task completion", "Make service scope, coverage and request steps immediately clear.", "A direct mobile-first task flow with location and action information prominent.", ["Service area and availability before long-form story", "Short request path with clear expectations"], "Help nearby customers confirm fit and contact the business."),
                              ("local-trust-and-scope", "Local trust and scope", "Reduce uncertainty by explaining what the service covers and how work proceeds.", "A restrained service explanation with verified proof near scope details.", ["Service boundaries and process", "Credentials and testimonials only when confirmed"], "Support careful selection without fabricating reputation or response times.")),
            "subscription": (("transparent-membership", "Transparent membership", "Make recurring value, cost and terms understandable before commitment.", "A comparison-led plan system with billing cadence and terms easy to find.", ["Price and inclusions before lifestyle imagery", "Renewal, pause and cancellation details near conversion"], "Enable informed signup and reduce commitment ambiguity."),
                             ("ongoing-value-journey", "Ongoing value journey", "Explain how the recurring service fits into the customer's ongoing routine.", "A lifecycle narrative supported by concrete plan and management details.", ["Show first-use and ongoing delivery stages", "Keep terms and account management prominent"], "Explain continued use without promising unverified outcomes.")),
            "consumer_ecommerce": (("comparison-commerce", "Comparison-led commerce", "Help shoppers compare confirmed product attributes and make a confident selection.", "A scannable catalogue with filters only when the product data supports them.", ["Category and comparison before campaign storytelling", "Price, stock and delivery details near purchase"], "Reduce selection effort and make purchase conditions clear."),
                                   ("curated-discovery", "Curated product discovery", "Introduce a smaller set of relevant products through use cases and editorial context.", "A guided discovery path with clear routes back to specifications and comparison.", ["Use case and collection entry points", "Product facts remain accessible beside imagery"], "Support browsing while preserving transparent product information.")),
        }
        pair = pairs.get(plan["category"])
        if pair:
            model_text = _as_text(_profile_value(profile, "business_model")).casefold()
            audience_text = _as_text(_profile_value(profile, "target_audience")).casefold()
            if plan["category"] == "b2b_technology" and any(word in f"{model_text} {audience_text}" for word in ("consumer", "individual", "subscription", "personal")) and not any(word in model_text for word in ("enterprise", "procurement", "b2b")):
                pair = (
                    ("consumer-onboarding", "Self-service product clarity", "Help an individual understand the product, begin using it and choose a plan without a sales-led process.", "A compact product-led hierarchy that demonstrates real tasks and keeps signup expectations clear.", ["Core task and product fit first", "Setup and plan terms close to signup"], "Support self-directed evaluation with clear controls and transparent commitment."),
                    ("consumer-workflow", "Everyday workflow", "Show how the supplied product fits into a user's routine and supports repeat use.", "A workflow-led story with functional interface examples and a short path to first use.", ["Use routine and workflow as entry points", "Keep feature detail available without overwhelming onboarding"], "Reduce setup uncertainty and explain ongoing use without promising productivity gains."),
                )
            result = []
            for identifier, name, concept, visual, layout, ux in pair:
                result.append({
                    "id": identifier, "name": name, "concept": concept,
                    "perception": "Clear, useful and appropriate to the supplied business context",
                    "visual": visual,
                    "colour": "Use supplied identity colors; any additional palette remains a provisional proposal and requires contrast checks.",
                    "type": "Prioritize readable hierarchy and task-specific information; verify font licensing.",
                    "layout": layout,
                    "imagery": "Use only accurate, authorized assets; do not imply unverified outcomes, clients or product attributes.",
                    "ux": ux,
                    "motion": ["Use no decorative motion by default; add only accessible feedback that improves the task."],
                    "technical": "Use semantic, responsive, maintainable components; add specialized interactions only for a confirmed user need.",
                })
            # Explicit audience/model context can reorder the alternatives but
            # never upgrades an inferred profile value to a confirmed fact.
            model = _as_text(_profile_value(profile, "business_model")).casefold()
            audience = _as_text(_profile_value(profile, "target_audience")).casefold()
            if plan["category"] == "b2b_technology" and any(word in audience for word in ("developer", "engineer", "technical evaluator")) and not any(word in audience for word in ("consumer", "individual")):
                return [result[0], result[1]]
            if plan["category"] == "b2b_technology" and any(word in audience for word in ("executive", "procurement", "finance", "business leader")) and not any(word in audience for word in ("developer", "engineer")):
                return [result[1], result[0]]
            if plan["category"] == "hospitality" and any(word in f"{model} {goals}" for word in ("takeaway", "pickup", "delivery", "order")):
                return [result[1], result[0]]
            if plan["category"] == "healthcare" and any(word in audience for word in ("hospital", "caregiver", "referrer")):
                return [result[1], result[0]]
            if plan["category"] == "subscription" and any(word in f"{model} {goals}" for word in ("membership", "retention", "renewal")):
                return [result[1], result[0]]
            return result
    if any(word in context for word in ("watch", "jewelry", "luxury", "artisan", "handmade", "craft")):
        candidates = [
            {"id": "craft-provenance", "name": "Material and provenance", "concept": "Make confirmed materials, making process and product detail the primary story.", "perception": "Considered, tactile and trustworthy", "visual": "Restrained compositions that give verified object details room; avoid unverified heritage cues.", "colour": "Start from supplied brand colors; otherwise keep color proposals provisional and validate contrast.", "type": "Pair a distinctive display face with highly legible product-detail typography; verify licensing.", "layout": ["Large product detail followed by concise evidence and specifications", "Editorial pacing with deliberate whitespace"], "imagery": "Original, licensed close-up imagery of actual products and confirmed process.", "ux": "Support inspection and comparison before asking for purchase or appointment.", "motion": ["Use only subtle transitions that clarify inspection; provide reduced-motion behavior."], "technical": "Prioritize responsive high-resolution imagery and fast product-detail delivery; avoid unnecessary 3D."},
            {"id": "precision-instrument", "name": "Precision instrument", "concept": "Explain function, engineering and choices through a clear product-information system.", "perception": "Precise, capable and transparent", "visual": "Structured grids and annotated detail, with decorative storytelling subordinate to product understanding.", "colour": "Use supplied colors for identity; use neutral functional surfaces only as a proposed system, not as asserted brand colors.", "type": "Prioritize highly readable labels, specifications and comparison data.", "layout": ["Specification-led product pages", "Persistent access to model comparison and service details"], "imagery": "Combine accurate product photography with diagrams only when verified product information exists.", "ux": "Make comparison, availability and the next purchase step straightforward.", "motion": ["Prefer static diagrams; animate only to explain a real mechanism."], "technical": "Use semantic HTML and optimized image delivery; no special rendering stack is justified by the brief."},
        ]
        if any(word in context for word in ("engineering", "precision", "instrument")):
            return [candidates[1], candidates[0]]
        return candidates


    if any(word in context for word in ("child", "children", "kid", "learning", "education", "school", "student")):
        candidates = [
            {"id": "guided-discovery", "name": "Guided discovery", "concept": "Organize the experience around a clear sequence of small learning or exploration steps.", "perception": "Encouraging, approachable and purposeful", "visual": "Warm, legible hierarchy with visual cues that clarify progress rather than decorate every surface.", "colour": "Use supplied identity colors; any additional palette is provisional and must pass contrast checks.", "type": "Choose friendly but highly readable type with clear hierarchy for the learner age range, which remains to be confirmed.", "layout": ["One primary task per view where the product supports it", "Progress and help remain easy to locate"], "imagery": "Use original illustrations or real imagery appropriate to the confirmed age group; avoid assumptions about users.", "ux": "Make instructions, progress and recovery from mistakes explicit; validate child and adult journeys separately.", "motion": ["Use short purposeful feedback only; respect reduced motion and allow interaction without animation."], "technical": "Prefer lightweight semantic components and touch/keyboard support; avoid canvas-only learning content."},
            {"id": "calm-learning-studio", "name": "Calm learning studio", "concept": "Create a focused environment that foregrounds lesson content, comprehension and trusted guidance.", "perception": "Calm, supportive and credible", "visual": "Low-clutter content layouts with predictable controls and visible separation between instruction and optional enrichment.", "colour": "Keep content contrast strong and chromatic decoration restrained; do not assert colors as the brand identity.", "type": "Use a legible text-first hierarchy for instructions, reading and adult-facing curriculum information.", "layout": ["Content-first lesson and curriculum pages", "Separate learner tasks from parent or educator information when needs differ"], "imagery": "Use imagery only when it supports comprehension or trust and has appropriate rights and alternatives.", "ux": "Prioritize predictable navigation, comprehension and parent/educator trust; confirm the primary user before detailed flows.", "motion": ["Default to minimal motion; add feedback only where it improves task understanding."], "technical": "Keep core learning accessible without animation or client-side visual effects."},
        ]
        if any(word in context for word in ("technical", "platform", "professional", "formal", "certification")):
            candidates[0]["id"] = "structured-learning"
            candidates[0]["name"] = "Structured learning system"
            candidates[0]["concept"] = "Make course structure, learner progress and verified outcomes easy to navigate."
            candidates[0]["visual"] = "Use a clear instructional hierarchy with progress cues and a credible course catalogue."
            candidates[0]["layout"] = ["Course catalogue organized by level and outcome", "Progress and lesson navigation remain predictable"]
            candidates[0]["ux"] = "Prioritize course discovery, progress continuity and transparent requirements."
        elif any(word in context for word in ("playful", "game", "fun", "imaginative")):
            candidates[0]["id"] = "playful-learning"
            candidates[0]["name"] = "Playful guided discovery"
            candidates[0]["concept"] = "Use small playful challenges to make learning actions understandable and motivating."
            candidates[0]["visual"] = "Use expressive but legible visual cues that reward progress without distracting from instructions."
            candidates[0]["layout"] = ["Short challenge sequences with visible progress", "Adult guidance remains distinct from child tasks"]
            candidates[0]["ux"] = "Use playful feedback to clarify progress and recovery, not as a substitute for instruction."
        return candidates
    if any(word in context for word in ("furniture", "modular", "interior", "sofa", "cabinet")):
        craft_first = any(word in context for word in ("premium", "luxury", "handmade", "artisan", "bespoke", "studio"))
        maker = {"id": "material-craft", "name": "Material and making", "concept": "Show how material choices and making detail create value, when those details are confirmed.", "perception": "Considered and tactile", "visual": "Use spacious compositions and close product detail; avoid unsupported heritage language.", "colour": "Start with supplied identity colors; otherwise keep palette proposals provisional.", "type": "Pair a distinctive heading style with readable specifications; verify licenses.", "layout": ["Room-setting imagery followed by material and dimension details", "Allow each product to have a considered visual sequence"], "imagery": "Use original, licensed imagery of the actual pieces, materials and finishes.", "ux": "Help customers understand materials, dimensions, customization and lead times before enquiry.", "motion": ["Use subtle image transitions only if they aid inspection; no 3D is required."], "technical": "Prioritize responsive product imagery and clear variants with a fast mobile experience."}
        modular = {"id": "modular-planning", "name": "Modular planning system", "concept": "Make configuration, fit and purchase choices understandable through a practical product system.", "perception": "Accessible, practical and configurable", "visual": "Use consistent product cards, dimension diagrams and comparison layouts.", "colour": "Use functional contrast and supplied identity colors; don't infer affordability from color styling.", "type": "Favor concise labels, dimension data and comparison readability.", "layout": ["Group ranges by room, module or use case", "Keep configuration and dimension information near each product"], "imagery": "Show real configurations and clearly label illustrative room scenes.", "ux": "Support comparison, fit checking and configuration before conversion.", "motion": ["Only add configuration feedback where it clarifies a real choice; keep static alternatives."], "technical": "Use maintainable product data and responsive comparison; defer interactive 3D unless validated as useful."}
        return [maker, modular] if craft_first else [modular, maker]
    if any(word in context for word in ("nonprofit", "conservation", "community", "advocacy", "charity")):
        return [
            {"id": "community-action", "name": "Community action", "concept": "Help visitors understand local relevance and take a clear, practical next step.", "perception": "Human, participatory and grounded", "visual": "People and place lead; use only authorized, accurately contextual imagery.", "colour": "Honor supplied identity; use restrained accessible contrast for action paths.", "type": "Use approachable, readable typography and clear action labels.", "layout": ["Local stories and participation paths", "Make volunteering, donating or learning actions easy to find without assuming which is primary"], "imagery": "Use consented, correctly captioned community imagery; never imply a story or outcome that is unverified.", "ux": "Clarify how to participate and what happens next.", "motion": ["Avoid motion that delays access to essential information."], "technical": "Favor lightweight pages, accessible forms and clear privacy notices."},
            {"id": "evidence-led-impact", "name": "Evidence-led impact", "concept": "Organize the story around verified goals, activities and measurable outcomes.", "perception": "Accountable, clear and credible", "visual": "Information-led hierarchy that distinguishes evidence, plans and aspirations.", "colour": "Use existing identity colors; any data colors require contrast and non-color labels.", "type": "Prioritize readable data labels and scannable explanations.", "layout": ["Separate current results from future goals", "Provide methodology and context beside impact claims"], "imagery": "Use documentary visuals only where rights, context and consent are established.", "ux": "Let funders, participants and community members reach the information relevant to them.", "motion": ["Use static charts by default; motion is optional and never the only way to perceive data."], "technical": "Choose accessible data components and optimize for low-bandwidth access."},
        ]
    return [
        {"id": "editorial-narrative", "name": "Editorial narrative", "concept": "Explain the offer through a deliberate narrative from audience need to verified value and action.", "perception": "Distinctive and considered", "visual": "Strong type hierarchy, intentional pacing and a small number of high-value visual moments.", "colour": "Use supplied brand colors; otherwise label any palette proposal as provisional and validate contrast.", "type": "Pair an expressive heading style with a highly readable body face, subject to licensing review.", "layout": ["Use narrative sequencing to make the offer understandable", "Give evidence and key actions clear visual prominence"], "imagery": "Use original, licensed imagery tied to verified products, services or process.", "ux": "Guide users from understanding to a relevant action without unsupported claims.", "motion": ["Use motion only to explain transitions or state; honor reduced-motion preferences."], "technical": "Keep the experience semantic, responsive and performant; add libraries only for demonstrated interaction needs."},
        {"id": "functional-clarity", "name": "Functional clarity", "concept": "Reduce friction by making choices, information and the next action immediately legible.", "perception": "Dependable, direct and easy to use", "visual": "A modular information system with predictable patterns and minimal decorative competition.", "colour": "Use supplied identity colors with contrast checks; avoid inventing a brand palette.", "type": "Favor readable type sizes, stable hierarchy and clear labels over stylistic novelty.", "layout": ["Group content by user task and decision", "Keep navigation and action placement consistent across pages"], "imagery": "Use imagery selectively where it clarifies a product, place or service.", "ux": "Prioritize task completion, transparent expectations and accessible controls.", "motion": ["Default to no decorative motion; animate only useful feedback with an accessible alternative."], "technical": "Prefer maintainable components, lightweight assets and progressive enhancement."},
    ]


def _profile_decision_patterns(db, industry: str | None, audience: str | None, business_model: str | None) -> dict[str, dict]:
    """Load only reviewed, data-driven patterns whose cited items remain eligible."""
    category, _ = classify_industry(industry)
    if not category or db is None:
        return {}
    model_kind = business_model_kind(business_model)
    audience_text = (audience or "").casefold()
    profiles = db.scalars(select(IndustryProfile).where(IndustryProfile.review_status == "approved").order_by(IndustryProfile.slug)).all()
    matched: dict[str, dict] = {}
    for profile in profiles:
        data = profile.profile_data or {}
        if data.get("industry_category") != category:
            continue
        for pattern in data.get("decision_patterns", []):
            decision_category = pattern.get("decision_category")
            if not decision_category or decision_category in matched:
                continue
            model_tags = pattern.get("business_model_tags", [])
            audience_tags = pattern.get("audience_tags", [])
            if model_tags and (not model_kind or model_kind not in model_tags):
                continue
            if audience_tags and not any(tag.casefold() in audience_text for tag in audience_tags):
                continue
            evidence_ids = pattern.get("evidence_item_ids", [])
            if not evidence_ids:
                continue
            items = db.scalars(select(KnowledgeItem).where(KnowledgeItem.id.in_(evidence_ids), KnowledgeItem.review_status == "approved").order_by(KnowledgeItem.id)).all()
            eligible = []
            for item in items:
                if not item.evidence_classification or item.evidence_classification == "hypothesis" or not item.source_id:
                    continue
                facets = {}
                for facet in item.facets:
                    facets.setdefault(facet.facet_type, []).append(facet.value)
                source = db.get(Source, item.source_id)
                if source is None or not source.url or not source.url.strip():
                    continue
                candidate = {
                    "knowledge_item_id": item.id, "title": item.title, "category": item.category,
                    "summary": item.summary, "details": item.details, "review_status": item.review_status,
                    "evidence_classification": item.evidence_classification, "source_locator": item.source_locator, "facets": facets,
                    "source": None if source is None else {"source_id": source.id, "name": source.name, "url": source.url,
                        "license": source.license, "repository_revision": source.repository_revision,
                        "last_verified_date": source.last_verified_date.isoformat() if source.last_verified_date else None,
                        "research_metadata": source.research_metadata or {}},
                }
                assessment = assess_evidence_relevance(candidate, decision_category=decision_category,
                    topic_terms=pattern.get("topic_terms", ""), industry=industry, audience=audience, business_model=business_model)
                if assessment["eligible"]:
                    assessment["limitations"] = list(dict.fromkeys(
                        assessment.get("limitations", []) + pattern.get("limitations", [])
                    ))
                    candidate["relevance"] = assessment
                    candidate["retrieval_mode"] = "approved_profile_pattern"
                    candidate["rank_score"] = 0.0
                    eligible.append(candidate)
            if eligible:
                matched[decision_category] = {**pattern, "evidence": eligible}
    return matched


def plan_retrieval(profile) -> list[tuple[str, str]]:
    context, _, _ = _trusted_context(profile)
    intents = []
    industry = _profile_value(profile, "industry")
    model = _profile_value(profile, "business_model")
    audience = _profile_value(profile, "target_audience")
    goals = _profile_value(profile, "business_goals")
    positioning = _profile_value(profile, "market_positioning")
    if industry or model:
        intents.append(("industry_business_model", f"{_as_text(industry)} {_as_text(model)} {context} industry design patterns"))
    if audience or goals:
        intents.append(("audience_ux", f"{_as_text(audience)} {_as_text(goals)} user experience task flow"))
    if positioning or _profile_value(profile, "brand_personality"):
        intents.append(("positioning_visual_identity", f"{_as_text(positioning)} {_as_text(_profile_value(profile, 'brand_personality'))} visual identity typography color"))
    intents.append(("accessibility_feasibility", "accessibility keyboard contrast responsive performance reduced motion"))
    deduplicated = []
    seen = set()
    for intent, query in intents:
        normalized = " ".join(query.casefold().split())
        if normalized.strip() and normalized not in seen:
            seen.add(normalized)
            deduplicated.append((intent, normalized))
    return deduplicated[:4]


def validate_decision_evidence(decision: CreativeDecisionObject, evidence_by_id: dict[str, dict]) -> None:
    relationship_ids = {relationship["evidence_id"] for relationship in decision.evidence_relationships}
    if relationship_ids != set(decision.evidence_ids):
        raise ValueError("Evidence relationship entries must match the decision evidence IDs")
    for evidence_id in decision.evidence_ids:
        item = evidence_by_id.get(evidence_id)
        if item is None or item.get("review_status") != "approved":
            raise ValueError("Decision evidence must reference an approved retrieved knowledge item")
        assessment = item.get("relevance") or {}
        if not assessment.get("eligible"):
            raise ValueError("Decision evidence is not sufficiently relevant to its topic")


def generate_creative_directions(profile, db) -> CreativeDirectionsResponse:
    candidates = _build_candidates(profile)
    strategy = derive_website_strategy(profile)
    audience = _as_text(_profile_value(profile, "target_audience")).casefold()
    positioning = _as_text(_profile_value(profile, "market_positioning")).casefold()
    differentiators = _as_text(_profile_value(profile, "differentiators")).casefold()
    product_scope = _as_text(_profile_value(profile, "products_services")).casefold()
    business_context = f"{audience} {positioning} {differentiators} {product_scope}"
    specific_workflow = any(term in business_context for term in ("purpose-built", "team-specific", "specialist", "specialized", "focused"))
    broad_workflow = any(term in business_context for term in ("flexible", "broad", "cross-functional", "across teams", "across an organization", "marketplace", "partners", "multiple credentials", "business learning", "organizations"))
    if specific_workflow or broad_workflow:
        emphasis = "specialist workflow depth" if specific_workflow and not broad_workflow else "routes across roles and use cases"
        source = "The supplied audience, positioning, differentiators, and offers indicate " + emphasis + "."
        for index, candidate in enumerate(candidates):
            if index == 0:
                candidate["name"] = "Workflow-led product evaluation" if specific_workflow and not broad_workflow else "Audience pathways and use cases"
                candidate["concept"] = f"Organize product discovery around {emphasis}, then connect confirmed capabilities to the requested next step."
                candidate["layout"] = [f"Lead with {emphasis}", "Place relevant capability detail and verified proof beside each use case"]
                candidate["ux"] = f"Help {audience or 'the stated audience'} assess fit through {emphasis}; keep the supplied action visible."
            else:
                candidate["name"] = "Capability-led exploration" if specific_workflow and not broad_workflow else "Catalog-led comparison"
                candidate["concept"] = f"Let visitors inspect the product or offer set through {emphasis}, with transparent boundaries and a clear action."
                candidate["layout"] = ["Expose product or program structure before broad brand narrative", f"Route visitors by {emphasis}"]
                candidate["ux"] = f"Support self-directed comparison across {emphasis}; do not imply unsupported features or results."
            candidate["visual"] += " " + source
    industry = _as_text(_profile_value(profile, "industry")) or None
    audience = _as_text(_profile_value(profile, "target_audience")) or None
    business_model = _as_text(_profile_value(profile, "business_model")) or None
    profile_patterns = _profile_decision_patterns(db, industry, audience, business_model)
    topic_by_category = {
        "visual": "visual identity layout composition", "color": "color contrast accessibility",
        "typography": "typography readability", "layout": "layout navigation information architecture",
        "imagery": "imagery photography illustration content", "ux": "user experience navigation conversion",
        "motion": "motion animation reduced motion", "technical": "performance responsive technical implementation",
    }
    query_cache: dict[str, list[dict]] = {}
    evidence_by_id: dict[str, dict] = {}
    relevance_by_id: dict[str, list[dict]] = {}
    brand_attrs = [attribute for attribute in profile.attributes if attribute.value is not None]
    related_names = [attribute.attribute for attribute in brand_attrs]
    related_provenance = {attribute.attribute: attribute.provenance for attribute in brand_attrs}
    conflicts = _profile_conflicts(profile)
    unresolved = profile.missing_information + conflicts

    directions = []
    for candidate in candidates:
        evidence_ids = []
        decisions = []
        decision_specs = [
            ("visual", "visual_philosophy", candidate["visual"], "visual identity layout composition"),
            ("color", "colour_strategy", candidate["colour"], "color contrast accessibility"),
            ("typography", "typography_strategy", candidate["type"], "typography readability"),
            ("layout", "layout_principles", "; ".join(candidate["layout"]), "layout navigation information architecture"),
            ("imagery", "imagery_approach", candidate["imagery"], "imagery accessibility content"),
            ("ux", "ux_interaction_philosophy", candidate["ux"], "user experience navigation conversion"),
            ("motion", "motion_recommendations", "; ".join(candidate["motion"]), "motion reduced motion performance"),
            ("technical", "technical_feasibility", candidate["technical"], "performance responsive technical feasibility"),
        ]
        for index, (category, _field, recommendation, terms) in enumerate(decision_specs, 1):
            if category not in query_cache:
                query = " ".join(part for part in (terms, industry or "", audience or "", business_model or "") if part)
                query_cache[category] = retrieve_evidence(db, [query], limit_per_query=8)["items"]
            relevant, _rejected = rank_relevant_evidence(
                query_cache[category], decision_category=category,
                topic_terms=topic_by_category[category], industry=industry,
                audience=audience, business_model=business_model, limit=2,
            )
            pattern = profile_patterns.get(category)
            if pattern:
                relevant = pattern["evidence"]
                recommendation = pattern["recommendation"]
            linked = []
            for item in relevant:
                identifier = item["knowledge_item_id"]
                linked.append(identifier)
                evidence_ids.append(identifier)
                evidence_by_id[identifier] = item
                relevance = {
                    "decision_category": category,
                    "relationship": item["relevance"]["relationship"],
                    "reason": item["relevance"]["reason"],
                    "rank_score": item.get("rank_score"),
                    "retrieval_intent": category,
                    "evidence_classification": item.get("evidence_classification") or "",
                    "source_locator": item.get("source_locator") or "",
                }
                relevance_by_id.setdefault(identifier, []).append(relevance)
            strategy_reason = f"Website strategy hypothesis: model={strategy.business_model.value}; audience={strategy.audience_emphasis.value}; journey={strategy.journey.value}; conversion={strategy.primary_conversion.value}. {strategy.journey.rationale}"
            decisions.append(CreativeDecisionObject(
                decision_id=f"{candidate['id']}-{category}", category=category,
                recommendation=recommendation,
                reasoning=(pattern.get("rationale", "This reviewed industry-profile pattern is applied only because its cited approved knowledge passed the decision relevance gate; it remains general guidance, not a fact about the submitted brand.") if pattern else "This is a provisional system interpretation derived from the selected direction. Retrieved evidence, if any, is contextual and does not establish a fact about the brand. " + strategy_reason),
                decision_type="recommendation" if pattern else "system_interpretation",
                related_profile_attributes=related_names,
                related_attribute_provenance=related_provenance,
                evidence_ids=linked,
                evidence_relationships=[{
                    "evidence_id": identifier,
                    "relationship": evidence_by_id[identifier]["relevance"]["relationship"],
                    "retrieval_intent": category,
                    "retrieval_mode": evidence_by_id[identifier]["retrieval_mode"],
                    "rank_score": str(evidence_by_id[identifier]["rank_score"]),
                    "decision_category": category,
                    "reason": evidence_by_id[identifier]["relevance"]["reason"],
                    "limitations": "; ".join(evidence_by_id[identifier]["relevance"].get("limitations", [])),
                    "evidence_classification": evidence_by_id[identifier].get("evidence_classification") or "",
                    "source_locator": evidence_by_id[identifier].get("source_locator") or "",
                    "source_url": (evidence_by_id[identifier].get("source") or {}).get("url") or "",
                } for identifier in linked],
                confidence="medium" if len(brand_attrs) >= 5 else "low",
                assumptions=[], tradeoffs=["The direction is a concept for evaluation, not a tested outcome."],
                unresolved_information=unresolved,
            ))
            validate_decision_evidence(decisions[-1], evidence_by_id)
        directions.append(CreativeDirection(
            direction_id=candidate["id"], name=candidate["name"], core_concept=candidate["concept"],
            intended_perception=candidate["perception"], visual_philosophy=candidate["visual"],
            colour_strategy=candidate["colour"], typography_strategy=candidate["type"],
            layout_principles=candidate["layout"], imagery_approach=candidate["imagery"],
            ux_interaction_philosophy=candidate["ux"], motion_recommendations=candidate["motion"],
            accessibility_considerations=["Use semantic structure and keyboard-operable controls.", "Check text/control contrast and never communicate meaning by color alone.", "Provide reduced-motion behavior when motion is used."],
            technical_feasibility=candidate["technical"], decisions=decisions,
            rationale=f"The direction responds to available profile information: {', '.join(related_names)}. Unknown or inferred profile values remain uncertain and are not promoted to facts.",
            assumptions=[], unresolved_questions=profile.questions + conflicts,
            advantages=["Provides a coherent organizing concept.", "Keeps accessibility and performance constraints explicit."],
            disadvantages=["Requires user review because no visual testing or brand-source verification has occurred."],
        ))

    confirmed = {attribute.attribute for attribute in profile.attributes if attribute.value is not None and attribute.provenance == "user_provided"}
    sufficient_for_recommendation = {"target_audience", "business_goals", "market_positioning"}.issubset(confirmed) and not conflicts
    recommended = candidates[0]["id"] if sufficient_for_recommendation else None
    tradeoffs = {
        direction.direction_id: [direction.disadvantages[0], direction.decisions[0].tradeoffs[0]]
        for direction in directions
    }
    criteria = {
        "brand_relevance": {candidate["id"]: ("Supported by user-provided audience, goal and positioning; still requires user review." if sufficient_for_recommendation else "Provisional: positioning and/or audience-goal relationship is not established by user-provided profile facts.") for candidate in candidates},
        "audience_suitability": {candidate["id"]: ("Can be assessed against the supplied audience." if _profile_value(profile, "target_audience") else "Unknown: audience is missing.") for candidate in candidates},
        "accessibility": {candidate["id"]: "Both include semantic, keyboard, contrast and motion considerations; implementation must verify them." for candidate in candidates},
        "technical_feasibility": {candidate["id"]: candidate["technical"] for candidate in candidates},
        "evidence_support": {candidate["id"]: ("Some decisions cite retrieved approved knowledge." if any(decision.evidence_ids for decision in direction.decisions) else "No relevant approved evidence was retrieved for the decisions.") for candidate, direction in zip(candidates, directions, strict=True)},
        "uncertainty": {candidate["id"]: ("Conflicting constraints need clarification." if conflicts else "Several key profile attributes remain unknown." if profile.missing_information else "Review profile inferences and confirm creative fit.") for candidate in candidates},
    }
    category_labels = {"visual": "visual identity", "color": "colour systems", "typography": "typography",
                       "layout": "layout/navigation", "imagery": "imagery", "ux": "UX and journeys",
                       "motion": "motion and interaction", "technical": "technical/performance"}
    categories_with_evidence = {decision.category for direction in directions for decision in direction.decisions if decision.evidence_ids}
    gaps = [f"No approved evidence passed the relevance gate for {label}." for category, label in category_labels.items() if category not in categories_with_evidence]
    comparison = DirectionComparison(
        criteria=criteria,
        recommendation_status="recommended" if recommended else "needs_more_information",
        recommended_direction_id=recommended,
        recommendation_rationale=(f"{recommended} is ordered first because the explicit user-provided audience, goal and positioning align with its rule-based context. This is a provisional fit judgment, not a success prediction." if recommended else "The user has not supplied enough confirmed audience, goal and positioning information to select a direction reliably; alternatives remain unranked."),
        knowledge_gaps=gaps,
        tradeoffs=tradeoffs,
    )
    evidence_payload = [
        {
            "evidence_id": item["knowledge_item_id"],
            "knowledge_item_id": item["knowledge_item_id"],
            "title": item["title"],
            "category": item["category"],
            "summary": item["summary"],
            "evidence_classification": item["evidence_classification"],
            "source_locator": item["source_locator"],
            "source": item["source"],
            "retrieval_mode": item["retrieval_mode"],
            "rank_score": item["rank_score"],
            "review_status": item["review_status"],
            "relationship": item["relevance"]["relationship"],
            "relevance_reason": item["relevance"]["reason"],
            "retrieval_intents": sorted({row["retrieval_intent"] for row in relevance_by_id[item["knowledge_item_id"]]}),
            "decision_relevance": relevance_by_id[item["knowledge_item_id"]],
            "limitations": item["relevance"].get("limitations", []),
        }
        for item in evidence_by_id.values()
    ]
    return CreativeDirectionsResponse(brand_profile=profile, directions=directions, comparison=comparison,
                                      evidence=evidence_payload)
