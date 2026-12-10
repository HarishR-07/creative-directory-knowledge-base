from app.creative_engine.schemas import CreativeBriefRequest
from app.creative_engine.service import understand_brand
from app.creative_engine.reasoning import generate_creative_directions
from app.creative_engine.evidence import rank_relevant_evidence
from app.creative_engine.blueprint import build_website_blueprint
from app.creative_engine.schemas import WebsiteBlueprintRequest
from app.creative_engine.strategy import derive_website_strategy


FICTIONAL_CASES = [
    {"id": "furniture-premium", "name": "Moss & Beam Studio", "description": "Handmade furniture studio focused on premium walnut tables", "industry": "Furniture", "business_model": "Made to order", "audience": ["Design-conscious homeowners"], "positioning": "Premium, hand-finished and made in small batches", "goal": ["Book a design consultation"], "personality": ["Warm", "craft-focused"], "visual_identity": {"colors": ["#49382A"]}},
    {"id": "furniture-modular", "name": "GridHome", "description": "Affordable modular furniture manufacturer", "industry": "Furniture", "business_model": "Direct to consumer", "audience": ["Renters furnishing small spaces"], "positioning": "Affordable modular furniture with clear dimensions", "goal": ["Compare modules and purchase"], "personality": ["Practical"]},
    {"id": "watch-collector", "name": "Aster Chronometry", "description": "Independent mechanical watchmaker", "industry": "Watches", "business_model": "Appointment sales", "audience": ["Collectors"], "positioning": "Precision instruments for collectors", "goal": ["Schedule a viewing"]},
    {"id": "watch-gift", "name": "Minute Gift Co", "description": "Watch retailer with gift services", "industry": "Watches", "business_model": "Ecommerce", "audience": ["Gift buyers"], "positioning": "Easy-to-choose gifts at accessible prices", "goal": ["Buy a gift"]},
    {"id": "learning-technical", "name": "CourseFoundry", "description": "Technical learning platform for certification", "industry": "Education", "business_model": "Subscription", "audience": ["Working developers"], "positioning": "Structured preparation for technical certification", "goal": ["Enroll in a course"]},
    {"id": "learning-playful", "name": "Bright Acorn", "description": "Playful reading games for children", "industry": "Education", "business_model": "Family subscription", "audience": ["Children and parents"], "positioning": "Playful practice for early readers", "goal": ["Start a trial"]},
    {"id": "learning-formal", "name": "Civic Skills Institute", "description": "Formal professional training", "industry": "Education", "business_model": "Institutional contracts", "audience": ["Public sector teams"], "positioning": "Reliable compliance training with clear accreditation", "goal": ["Request a program proposal"]},
    {"id": "coffee-premium", "name": "Copper Finch", "description": "Small-batch coffee roaster", "industry": "Food and beverage", "business_model": "Ecommerce and subscription", "audience": ["Specialty coffee drinkers"], "positioning": "Seasonal single-origin coffees", "goal": ["Choose a subscription"]},
    {"id": "coffee-accessible", "name": "Daily Ground", "description": "Coffee subscription for busy households", "industry": "Food and beverage", "business_model": "Subscription", "audience": ["Busy families"], "positioning": "Simple dependable coffee delivered monthly", "goal": ["Start a subscription"]},
    {"id": "health-clinic", "name": "Aster Dental", "description": "Neighborhood family dental clinic", "industry": "Healthcare", "business_model": "Local appointments", "audience": ["Families"], "positioning": "Friendly ongoing dental care", "goal": ["Book an appointment"]},
    {"id": "security-b2b", "name": "Northwall Security", "description": "Cybersecurity services for small financial firms", "industry": "Professional services", "business_model": "B2B retainer", "audience": ["Risk leaders"], "positioning": "Practical security with clear remediation", "goal": ["Request an assessment"]},
    {"id": "nonprofit-conservation", "name": "River Signal", "description": "River habitat conservation nonprofit", "industry": "Nonprofit", "business_model": "Donations and grants", "audience": ["Local residents and funders"], "positioning": "Community-led river habitat restoration", "goal": ["Volunteer"]},
    {"id": "hospitality-farm", "name": "Lantern Farm", "description": "Farm stay and orchard tours", "industry": "Hospitality", "business_model": "Direct booking", "audience": ["Regional travelers"], "positioning": "Quiet rural stays and seasonal activities", "goal": ["Check availability"]},
    {"id": "manufacturing", "name": "GaugeWorks", "description": "Industrial sensor manufacturer", "industry": "Manufacturing", "business_model": "B2B distribution", "audience": ["Plant engineers"], "positioning": "Reliable measurement in harsh conditions", "goal": ["Find a product specification"]},
    {"id": "sparse", "name": "New Service", "description": "A new local service", "industry": None, "business_model": None, "audience": [], "positioning": None, "goal": []},
    {"id": "uncertain-conflict", "name": "Motion Maybe", "description": "A service company considering a new website", "industry": None, "business_model": None, "audience": [], "positioning": None, "goal": [], "preferences": ["Use animation in the interface"], "restrictions": ["No animation or motion"]},
]


RETRIEVAL_EVALUATION_CASES = [
    {"id": "premium-product", "industry": "watches", "category": "visual", "topic": "visual identity craft materials", "title": "Craft visual identity for watches", "summary": "Visual identity guidance for watch product craft and material storytelling."},
    {"id": "affordable-product", "industry": "furniture", "category": "layout", "topic": "layout navigation product comparison", "title": "Furniture product comparison layout", "summary": "Layout and navigation guidance for product comparison and dimensions."},
    {"id": "healthcare-service", "industry": "healthcare", "category": "accessibility", "topic": "accessibility keyboard screen reader", "title": "Accessible healthcare service patterns", "summary": "Accessibility guidance for keyboard, screen reader and service forms."},
    {"id": "education-platform", "industry": "education", "category": "accessibility", "topic": "accessibility learning keyboard", "title": "Accessible learning interface", "summary": "Learning accessibility, keyboard navigation and readable instructions."},
    {"id": "hospitality", "industry": "hospitality", "category": "imagery", "topic": "imagery photography place", "title": "Hospitality place photography", "summary": "Photography and imagery guidance for depicting guest places accurately."},
    {"id": "nonprofit", "industry": "nonprofit", "category": "ux", "topic": "user experience conversion donation", "title": "Nonprofit donation user experience", "summary": "Donation conversion and user experience for nonprofit participation."},
    {"id": "b2b-technology", "industry": "technology", "category": "technical", "topic": "performance responsive implementation", "title": "B2B technology performance", "summary": "Technical implementation guidance for responsive performance and product documentation."},
    {"id": "local-service", "industry": "local services", "category": "ux", "topic": "user experience navigation appointment", "title": "Local service appointment navigation", "summary": "User experience and navigation patterns for appointment booking."},
    {"id": "creative-agency", "industry": "creative services", "category": "typography", "topic": "typography readability hierarchy", "title": "Creative agency typography hierarchy", "summary": "Typography and readability guidance for creative service case studies."},
    {"id": "subscription", "industry": "subscription", "category": "ux", "topic": "user experience conversion subscription", "title": "Subscription conversion journey", "summary": "User experience guidance for transparent subscription conversion and renewal."},
]


INDUSTRY_BLUEPRINT_CASES = [
    {"id":"dental-clinic","industry":"Healthcare","model":"Appointment booking","description":"Private dental clinic offering family appointments","audience":["Patients and parents"],"goal":["Book an appointment"],"action":"Request an appointment"},
    {"id":"specialty-hospital","industry":"Healthcare","model":"Hospital services","description":"Multi-specialty hospital with several departments and locations","audience":["Patients, caregivers and referring professionals"],"goal":["Find a department"],"action":"Find a department"},
    {"id":"self-paced-learning","industry":"Education","model":"Self-paced subscription","description":"Online self-paced learning platform for working adults","audience":["Adult learners"],"goal":["Enroll in a course"],"action":"Explore courses"},
    {"id":"live-tutoring","industry":"Education","model":"Live tutoring service","description":"Live tutoring service for school students","audience":["Students and parents"],"goal":["Book a tutoring session"],"action":"Book a session"},
    {"id":"fine-dining","industry":"Hospitality","model":"Restaurant reservations","description":"Fine-dining restaurant with table reservations","audience":["Dinner guests"],"goal":["Reserve a table"],"action":"Reserve a table"},
    {"id":"quick-service-food","industry":"Hospitality","model":"Takeaway and delivery","description":"Quick-service food business with pickup and delivery","audience":["Local customers"],"goal":["Place an order"],"action":"View ordering options"},
    {"id":"premium-watch","industry":"Luxury watches","model":"Appointment sales","description":"Premium handcrafted watch brand selling by appointment","audience":["Watch collectors"],"goal":["Arrange a viewing"],"action":"Arrange a viewing"},
    {"id":"affordable-watch","industry":"Consumer ecommerce","model":"Ecommerce","description":"Affordable mass-market watch retailer","audience":["Value-conscious shoppers"],"goal":["Compare and purchase watches"],"action":"Shop watches"},
    {"id":"enterprise-security","industry":"B2B SaaS","model":"Enterprise sales","description":"Enterprise cybersecurity SaaS for security teams","audience":["Security leaders and technical evaluators"],"goal":["Request a demo"],"action":"Request a demo"},
    {"id":"consumer-productivity","industry":"Technology","model":"Consumer subscription","description":"Consumer productivity application for individual users","audience":["Independent professionals"],"goal":["Start a subscription"],"action":"Compare plans"},
    {"id":"consulting","industry":"Professional services","model":"Consulting","description":"Management consulting firm providing advisory services","audience":["Business leaders"],"goal":["Request a consultation"],"action":"Discuss a project"},
    {"id":"property-listings","industry":"Real estate","model":"Lead generation","description":"Property agency with residential listings and viewings","audience":["Home buyers"],"goal":["Find a property"],"action":"Search properties"},
    {"id":"nonprofit","industry":"Nonprofit","model":"Donations and volunteering","description":"Community nonprofit coordinating local conservation","audience":["Residents, donors and volunteers"],"goal":["Volunteer"],"action":"Find ways to participate"},
    {"id":"creative-agency","industry":"Creative agency","model":"Portfolio and lead generation","description":"Independent creative studio offering design services","audience":["Prospective clients"],"goal":["Enquire about a project"],"action":"Discuss a project"},
    {"id":"local-plumber","industry":"Local service","model":"Appointment booking","description":"Local plumbing service for residential repairs","audience":["Nearby homeowners"],"goal":["Request a repair"],"action":"Request service"},
    {"id":"subscription-coffee","industry":"Subscription business","model":"Recurring ecommerce","description":"Coffee subscription with recurring monthly delivery","audience":["Coffee drinkers"],"goal":["Subscribe"],"action":"Compare subscriptions"},
    {"id":"healthcare-sparse","industry":"Healthcare","model":"Appointment booking","description":"New care practice; services and audience not yet confirmed","audience":[],"goal":[],"action":None},
    {"id":"education-institutional","industry":"Education","model":"Institutional contracts","description":"Professional education provider serving public sector teams","audience":["Training managers"],"goal":["Request a program proposal"],"action":"Request a proposal"},
    {"id":"hospitality-hotel","industry":"Hospitality","model":"Direct booking","description":"Small hotel offering overnight stays and local experiences","audience":["Regional travelers"],"goal":["Check availability"],"action":"Check availability"},
    {"id":"professional-legal","industry":"Professional services","model":"Lead generation","description":"Small legal advisory practice","audience":["Small business owners"],"goal":["Request an initial discussion"],"action":"Contact the practice"},
]

CONTRASTIVE_BLUEPRINT_PAIRS = [
    ("dental-clinic", "specialty-hospital"),
    ("self-paced-learning", "live-tutoring"),
    ("premium-watch", "affordable-watch"),
    ("enterprise-security", "consumer-productivity"),
    ("fine-dining", "quick-service-food"),
]


def _profile_action(case: dict) -> str:
    return case["action"] or "Primary action to be confirmed"


def evaluate_industry_blueprints(db) -> dict:
    """Generate structural, deterministic blueprint comparisons for fictional briefs."""
    from app.creative_engine.reasoning import generate_creative_directions
    from app.creative_engine.schemas import CreativeBriefRequest
    from app.creative_engine.service import understand_brand

    records = {}
    results = []
    for case in INDUSTRY_BLUEPRINT_CASES:
        brand = {
            "name": f"Synthetic {case['id']}", "business_description": case["description"],
            "industry": case["industry"], "business_model": case["model"],
            "target_audience": case["audience"], "objectives": case["goal"],
        }
        if case["action"]:
            brand["desired_action"] = case["action"]
        request = WebsiteBlueprintRequest.model_validate({"brand": brand, "selected_direction_id": "placeholder"})
        brief = CreativeBriefRequest.model_validate({"brand": brand})
        profile = understand_brand(brief, db)
        directions = generate_creative_directions(profile, db)
        selected = directions.directions[0]
        request.selected_direction_id = selected.direction_id
        response = build_website_blueprint(request, db)
        blueprint = response.blueprint
        pages = blueprint.pages
        section_categories = sorted({section.name.casefold() for page in pages for section in page.sections})
        record = {
            "case_id": case["id"], "industry": case["industry"], "business_model": case["model"],
            "audience": case["audience"], "selected_direction": response.selected_direction.direction_id,
            "pages": [{"name": page.name, "slug": page.slug, "purpose": page.purpose,
                       "sections": [section.name for section in page.sections], "primary_action": page.primary_action}
                      for page in pages],
            "section_categories": section_categories,
            "user_journeys": blueprint.ux_conversion_strategy.get("journeys", []),
            "primary_actions": sorted({page.primary_action for page in pages}),
            "trust_requirements": [section.rationale for page in pages for section in page.sections if any(word in section.rationale.casefold() for word in ("trust", "verify", "verified", "credential", "claim", "proof"))],
            "content_hierarchy": list(response.selected_direction.layout_principles),
            "creative_philosophy": response.selected_direction.visual_philosophy,
            "interaction_recommendations": list(response.selected_direction.motion_recommendations),
            "evidence_references": sorted({evidence_id for page in pages for section in page.sections for evidence_id in section.evidence_ids}),
            "completeness": blueprint.completeness,
            "failed_checks": [],
        }
        evidence_pack_ids = {item.evidence_id for item in response.evidence}
        checks = {
            "unique_page_slugs": len({page["slug"] for page in record["pages"]}) == len(record["pages"]),
            "page_purposes_present": all(page["purpose"].strip() for page in record["pages"]),
            "sections_have_distinct_purposes": all(section.purpose.strip() for page in pages for section in page.sections),
            "selected_direction_connected": blueprint.visual_strategy.get("selected_direction_id") == selected.direction_id and any(section.visual_treatment == selected.visual_philosophy for page in pages for section in page.sections),
            "unknown_audience_preserved": bool(case["audience"]) or profile.missing_information,
            "section_evidence_is_traceable": all(set(section.evidence_ids) <= evidence_pack_ids for page in pages for section in page.sections),
            "section_accessibility_and_mobile_guidance_present": all(section.accessibility_requirements and section.mobile_behavior for page in pages for section in page.sections),
            "primary_action_consistent": all(page.primary_action == _profile_action(case) for page in pages),
        }
        record["checks"] = checks
        record["passed"] = all(checks.values())
        record["failed_checks"] = [name for name, passed in checks.items() if not passed]
        records[case["id"]] = record
        results.append(record)

    contrasts = []
    for left_id, right_id in CONTRASTIVE_BLUEPRINT_PAIRS:
        left, right = records[left_id], records[right_id]
        left_pages = {(page["slug"], page["name"]) for page in left["pages"]}
        right_pages = {(page["slug"], page["name"]) for page in right["pages"]}
        left_sections = set(left["section_categories"])
        right_sections = set(right["section_categories"])
        checks = {
            "page_architecture_differs": left_pages != right_pages,
            "section_selection_differs": left_sections != right_sections,
            "primary_action_differs": left["primary_actions"] != right["primary_actions"],
            "selected_direction_differs": left["selected_direction"] != right["selected_direction"],
            "content_hierarchy_differs": left["content_hierarchy"] != right["content_hierarchy"],
            "creative_philosophy_differs": left["creative_philosophy"] != right["creative_philosophy"],
            "interaction_approach_differs": left["interaction_recommendations"] != right["interaction_recommendations"],
        }
        # A contrast passes only if structural and task differences exist;
        # changes in labels or direction names alone cannot satisfy it.
        passed = checks["section_selection_differs"] and checks["primary_action_differs"] and sum(checks.values()) >= 3
        contrasts.append({"case_ids": [left_id, right_id], "checks": checks, "passed": passed})
    from app.creative_engine.industry_intelligence import resolve_industry_plan
    industry_categories = sorted({resolve_industry_plan(case["industry"])["category"] for case in INDUSTRY_BLUEPRINT_CASES})
    return {
        "case_count": len(results), "industry_categories": industry_categories,
        "passed_cases": sum(row["passed"] for row in results), "failed_cases": [row for row in results if not row["passed"]],
        "contrast_count": len(contrasts), "passed_contrasts": sum(row["passed"] for row in contrasts),
        "failed_contrasts": [row for row in contrasts if not row["passed"]], "contrasts": contrasts,
        "results": results,
        "limitations": ["All cases are fictional and synthetic; checks measure structural differences and deterministic rule behavior, not subjective creative quality, conversion outcomes, factual correctness, or regulatory compliance.", "Industry planning archetypes are hypotheses; approved knowledge is attached only through the existing evidence relevance gate."],
    }


def evaluate_real_brand_strategies(db) -> dict:
    """Run the committed eight-case benchmark and report structural contrasts, not quality scores."""
    cases_path = Path(__file__).resolve().parents[3] / "data" / "benchmarks" / "real_brand_cases.json"
    cases = json.loads(cases_path.read_text(encoding="utf-8"))["cases"]
    records = {}
    for case in cases:
        brand = {"name": case["name"], "business_description": case["description"],
                 "industry": case["industry"], "business_model": case["business_model"],
                 "products_services": case["products_services"], "target_audience": case["audience"],
                 "market_positioning": case["positioning"], "differentiators": case["differentiators"],
                 "objectives": case["objectives"], "desired_action": case["action"]}
        profile = understand_brand(CreativeBriefRequest.model_validate({"brand": brand}), db)
        directions = generate_creative_directions(profile, db)
        direction = directions.directions[0]
        blueprint = build_website_blueprint(WebsiteBlueprintRequest.model_validate(
            {"brand": brand, "selected_direction_id": direction.direction_id}), db).blueprint
        records[case["id"]] = {
            "strategy": derive_website_strategy(profile).model_dump(mode="json"),
            "direction": {"name": direction.name, "concept": direction.core_concept,
                          "layout": direction.layout_principles, "journey": direction.ux_interaction_philosophy},
            "pages": [{"name": page.name, "slug": page.slug,
                       "sections": [section.name for section in page.sections],
                       "actions": [action for section in page.sections for action in section.actions],
                       "interactions": [item for section in page.sections for item in section.interaction_behavior]}
                      for page in blueprint.pages],
        }
    contrasts = []
    def conversion_class(record):
        action = record["strategy"]["primary_conversion"]["value"].casefold()
        if any(term in action for term in ("buy", "purchase", "subscribe", "enroll", "enrol", "trial", "lesson")):
            return "direct transaction or activation"
        if any(term in action for term in ("demo", "consult", "proposal", "contact", "request", "enquiry", "inquiry")):
            return "contact or sales evaluation"
        if any(term in action for term in ("explore", "evaluate", "assess", "find", "understand")):
            return "guided discovery"
        return "unconfirmed"

    for left_id, right_id in (("linear", "atlassian-jira"), ("duolingo", "coursera")):
        left, right = records[left_id], records[right_id]
        dimensions = {
            "business_strategy": left["strategy"]["business_model"]["value"] != right["strategy"]["business_model"]["value"],
            "audience_emphasis": left["strategy"]["content_need"]["value"] != right["strategy"]["content_need"]["value"],
            "positioning": left["direction"]["concept"] != right["direction"]["concept"],
            "creative_direction": left["direction"]["layout"] != right["direction"]["layout"],
            "visitor_journey": left["strategy"]["journey"]["value"] != right["strategy"]["journey"]["value"],
            "homepage_architecture": left["pages"][0]["sections"] != right["pages"][0]["sections"],
            "page_selection": [(p["slug"], p["name"]) for p in left["pages"]] != [(p["slug"], p["name"]) for p in right["pages"]],
            "section_selection": [p["sections"] for p in left["pages"]] != [p["sections"] for p in right["pages"]],
            "conversion_strategy": conversion_class(left) != conversion_class(right),
            "interaction_requirements": [p["interactions"] for p in left["pages"]] != [p["interactions"] for p in right["pages"]],
        }
        structural = sum(dimensions[key] for key in ("homepage_architecture", "page_selection", "section_selection", "conversion_strategy", "interaction_requirements"))
        contrasts.append({"case_ids": [left_id, right_id], "dimensions": dimensions,
                          "passed": structural >= 2 and sum(dimensions.values()) >= 4})
    return {"case_count": len(records), "cases": records, "contrasts": contrasts,
            "limitations": ["Compares deterministic structure and explicit strategy signals only; it is not a human creative-quality rating.",
                            "Heuristic classifications are planning inferences from the committed briefs, not validated customer research."]}


def evaluate_retrieval_cases() -> dict:
    """Exercise deterministic relevance decisions against synthetic evidence."""
    results = []
    for case in RETRIEVAL_EVALUATION_CASES:
        correct = {"knowledge_item_id": f"relevant-{case['id']}", "title": case["title"], "category": case["category"],
                   "summary": case["summary"], "details": None, "evidence_classification": "research_finding", "review_status": "approved", "source": None,
                   "retrieval_mode": "keyword", "rank_score": 0.01, "facets": {"industry": [case["industry"]]}}
        misleading = {**correct, "knowledge_item_id": f"wrong-industry-{case['id']}", "facets": {"industry": ["unrelated industry"]}, "rank_score": 0.99}
        category_decoy = {**correct, "knowledge_item_id": f"wrong-category-{case['id']}", "category": "unrelated", "rank_score": 0.98}
        unapproved = [{**correct, "knowledge_item_id": f"{status}-{case['id']}", "review_status": status}
                      for status in ("draft", "pending_review", "rejected", "archived")]
        candidates = [misleading, category_decoy, *unapproved, correct]
        first, rejected = rank_relevant_evidence(candidates, decision_category=case["category"], topic_terms=case["topic"], industry=case["industry"], limit=2)
        second, _ = rank_relevant_evidence(candidates, decision_category=case["category"], topic_terms=case["topic"], industry=case["industry"], limit=2)
        rejected_ids = {row["evidence_id"] for row in rejected}
        checks = {
            "relevant_approved_match_selected": bool(first) and first[0]["knowledge_item_id"] == correct["knowledge_item_id"],
            "wrong_industry_excluded": misleading["knowledge_item_id"] in rejected_ids,
            "wrong_category_excluded": category_decoy["knowledge_item_id"] in rejected_ids,
            "nonapproved_states_excluded": all(row["knowledge_item_id"] in rejected_ids for row in unapproved),
            "stable_order": [row["knowledge_item_id"] for row in first] == [row["knowledge_item_id"] for row in second],
        }
        results.append({"case_id": case["id"], "checks": checks, "passed": all(checks.values())})
    return {"case_count": len(results), "passed_cases": sum(row["passed"] for row in results),
            "failed_cases": [row for row in results if not row["passed"]], "results": results,
            "limitations": ["Synthetic checks validate deterministic filtering and ranking only; they do not prove factual correctness, source authority, or creative quality."]}


def evaluate_fictional_cases(db) -> dict:
    results = []
    signatures = {}
    for case in FICTIONAL_CASES:
        brand = {
            "name": case["name"], "business_description": case["description"],
            "products_services": [], "target_audience": case["audience"],
            "market_positioning": case["positioning"], "objectives": case["goal"],
            "brand_personality": case.get("personality", []),
            "preferences": case.get("preferences", []), "restrictions": case.get("restrictions", []),
            "existing_visual_identity": case.get("visual_identity", {}),
        }
        if case["industry"]:
            brand["industry"] = case["industry"]
        if case["business_model"]:
            brand["business_model"] = case["business_model"]
        request = CreativeBriefRequest.model_validate({"brand": brand})
        profile = understand_brand(request)
        response = generate_creative_directions(profile, db).model_dump(mode="json")
        reference_ids = {item["evidence_id"] for item in response["evidence"]}
        decision_ids = {evidence_id for direction in response["directions"] for decision in direction["decisions"] for evidence_id in decision["evidence_ids"]}
        passed = {
            "two_directions": len(response["directions"]) >= 2,
            "evidence_integrity": decision_ids <= reference_ids,
            "confirmed_fields_preserved": (not case["audience"] and any(attribute["attribute"] == "target_audience" and attribute["value"] is None and attribute["provenance"] == "unknown" for attribute in response["brand_profile"]["attributes"])) or any(attribute["attribute"] == "target_audience" and attribute["value"] == case["audience"] and attribute["provenance"] == "user_provided" for attribute in response["brand_profile"]["attributes"]),
            "sparse_case_withholds_recommendation": case["audience"] or response["comparison"]["recommendation_status"] == "needs_more_information",
            "contradiction_withholds_recommendation": case["id"] != "uncertain-conflict" or (response["comparison"]["recommendation_status"] == "needs_more_information" and any("conflict" in question for direction in response["directions"] for question in direction["unresolved_questions"])),
        }
        signatures[case["id"]] = tuple(direction["direction_id"] for direction in response["directions"])
        results.append({"case_id": case["id"], "passed": all(passed.values()), "checks": passed, "recommendation_status": response["comparison"]["recommendation_status"]})
    contrastive = {
        "same_industry_positioning_differs": signatures["furniture-premium"] != signatures["furniture-modular"],
        "learning_business_models_differ": signatures["learning-technical"] != signatures["learning-playful"],
    }
    return {
        "case_count": len(results),
        "passed_cases": sum(result["passed"] for result in results),
        "failed_cases": [result for result in results if not result["passed"]],
        "checks": results,
        "contrastive_checks": contrastive,
        "limitations": ["Automated checks validate provenance, schema structure, evidence ID integrity and deterministic rule effects; they do not score creative quality.", "Human review is required for distinctiveness, suitability, accessibility quality and business outcomes."],
    }
import json
from pathlib import Path
