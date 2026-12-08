from app.creative_engine.schemas import CreativeBriefRequest
from app.creative_engine.service import understand_brand
from app.creative_engine.reasoning import generate_creative_directions
from app.creative_engine.evidence import rank_relevant_evidence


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


def evaluate_retrieval_cases() -> dict:
    """Exercise deterministic relevance decisions against synthetic evidence."""
    results = []
    for case in RETRIEVAL_EVALUATION_CASES:
        correct = {"knowledge_item_id": f"relevant-{case['id']}", "title": case["title"], "category": case["category"],
                   "summary": case["summary"], "details": None, "review_status": "approved", "source": None,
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
