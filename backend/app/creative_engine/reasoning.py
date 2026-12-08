import re

from app.creative_engine.evidence import rank_relevant_evidence, retrieve_evidence
from app.creative_engine.schemas import (
    CreativeDecisionObject,
    CreativeDirection,
    CreativeDirectionsResponse,
    DirectionComparison,
)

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
    industry = _as_text(_profile_value(profile, "industry")) or None
    audience = _as_text(_profile_value(profile, "target_audience")) or None
    business_model = _as_text(_profile_value(profile, "business_model")) or None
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
                }
                relevance_by_id.setdefault(identifier, []).append(relevance)
            decisions.append(CreativeDecisionObject(
                decision_id=f"{candidate['id']}-{category}", category=category,
                recommendation=recommendation,
                reasoning=f"This is a provisional design approach derived from the selected direction. General design evidence is linked only when retrieved content shares the decision topic; it does not establish a fact about the brand.",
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
