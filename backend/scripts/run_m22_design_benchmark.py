"""Generate a repeatable 15-brief M22 design benchmark with honest score states."""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path
import sys

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.creative_engine.blueprint import build_website_blueprint
from app.creative_engine.reasoning import generate_creative_directions
from app.creative_engine.schemas import CreativeBriefRequest, WebsiteBlueprintRequest
from app.creative_engine.service import understand_brand
from app.db import Base

INPUT = ROOT / "data/benchmarks/m22_design_briefs.v1.json"
OUTPUT = ROOT / "data/benchmarks/m22_design_benchmark_report.v1.json"

BRIEFS = [
    ("saas", "Orbit Desk", "A workflow platform for small operations teams.", "operations managers",
     "Explain workflows and earn product demos.", "confident, clear, modern", "Product overview, demo request, responsive navigation"),
    ("education", "Harbor Learning", "An online provider of professional courses and certificates.", "adult learners and employers",
     "Help visitors find relevant courses.", "optimistic, clear, encouraging", "Course search, outcomes, accessible enquiry"),
    ("healthcare", "Cedar Family Clinic", "A community clinic providing primary care and appointment services.", "patients and caregivers",
     "Explain services and support appointment requests.", "calm, trustworthy, welcoming", "Service details, appointment request, readable forms"),
    ("e-commerce", "Field & Found", "A small retailer selling durable outdoor equipment.", "weekend hikers and families",
     "Help people compare products and shop.", "practical, warm, adventurous", "Product categories, comparison, cart and checkout"),
    ("portfolio", "Mira Sen Studio", "An independent illustrator and art director.", "publishers and cultural organizations",
     "Show selected work and invite commissions.", "expressive, thoughtful, editorial", "Project gallery, case study pages, contact form"),
    ("finance", "Northline Credit Union", "A member-owned local financial cooperative.", "residents and small businesses",
     "Explain accounts and build confidence in membership.", "reassuring, clear, community-minded", "Account comparison, eligibility, secure sign-in route"),
    ("agency", "Common Practice", "A digital product and service design consultancy.", "public-interest and growth-stage teams",
     "Show expertise and start qualified conversations.", "direct, collaborative, precise", "Services, case studies, project enquiry"),
    ("hospitality", "Stillwater House", "A small lakeside hotel with dining and guided activities.", "couples and families planning a visit",
     "Present the stay and make booking information clear.", "relaxed, considered, welcoming", "Rooms, amenities, availability enquiry, location"),
    ("non-profit", "Open Shelf Network", "A nonprofit coordinating neighborhood libraries and reading programs.", "volunteers, donors and local families",
     "Explain programs and make participation easy.", "inclusive, hopeful, community-led", "Program discovery, volunteer and donation routes"),
    ("technology", "Relay Robotics", "A robotics company building warehouse automation tools.", "logistics teams and technical buyers",
     "Explain capabilities and support evaluation.", "technical, dependable, forward-looking", "Use cases, system details, contact sales"),
    ("architecture", "Atelier Coast", "An architecture studio focused on adaptive reuse.", "property owners and civic organizations",
     "Show built work and explain the studio process.", "material, measured, contemporary", "Projects, process, team and enquiry"),
    ("government", "Civic Access Office", "A municipal service helping residents complete common applications.", "residents using desktop and mobile devices",
     "Help residents find and complete services.", "plain, dependable, accessible", "Service finder, eligibility guidance, application links"),
    ("food", "Juniper Table", "A neighborhood restaurant with seasonal menus and private dining.", "local diners and event organizers",
     "Present menus and support reservations.", "sensory, relaxed, personal", "Menu, hours, location, reservation enquiry"),
    ("arts", "West Gate Theatre", "A regional performing arts venue with year-round productions.", "audiences, members and visiting artists",
     "Help audiences discover performances and tickets.", "dramatic, accessible, welcoming", "Event listings, access information, ticket links"),
    ("legal", "Morrow Legal Aid", "A nonprofit legal clinic supporting tenants and workers.", "people seeking free or low-cost legal help",
     "Make services and next steps easy to understand.", "clear, respectful, steady", "Eligibility, service areas, intake instructions"),
]

DIMENSIONS = (
    "relevance", "typography_specificity", "visual_hierarchy", "layout_suitability",
    "colour_system_quality", "motion_interaction_suitability", "industry_relevance",
    "accessibility", "originality_and_variety", "implementation_value",
)


def _input_cases():
    cases = []
    for index, (industry, name, description, audience, goal, personality, requirements) in enumerate(BRIEFS, 1):
        cases.append({
            "id": f"m22-{index:02d}-{industry}",
            "scenario_type": "fictional_internal_test_brief",
            "brand": {"name": name, "industry": industry, "business_model": "Information and service website",
                      "business_description": description, "products_services": [goal],
                      "target_audience": [audience], "brand_personality": personality.split(", "),
                      "objectives": [goal], "desired_action": goal, "preferences": [personality],
                      "restrictions": [], "existing_visual_identity": {"colors": [], "notes": None,
                      "logo_reference": None}},
            "functional_requirements": requirements,
        })
    return cases


def _automated_checks(brief, blueprint):
    output = blueprint["blueprint"]
    pages = output.get("pages", [])
    tokens = output.get("design_system", {}).get("color_tokens", [])
    typography = output.get("design_system", {}).get("typography_roles", [])
    sections = [section for page in pages for section in page.get("sections", [])]
    expected_fields = ("name", "purpose", "composition", "mobile_behavior")
    return {
        "relevance": {"state": "traceable", "industry_input": brief["brand"]["industry"],
                      "purpose_input": brief["brand"]["objectives"][0]},
        "typography_specificity": {"state": "presence_only", "role_count": len(typography),
                                   "roles": [item.get("role") for item in typography]},
        "visual_hierarchy": {"state": "presence_only", "section_count": len(sections),
                             "required_fields_present": all(all(section.get(key) for key in expected_fields) for section in sections)},
        "layout_suitability": {"state": "presence_only", "page_count": len(pages),
                               "responsive_guidance_present": bool(output.get("responsive_behavior"))},
        "colour_system_quality": {"state": "presence_only", "token_count": len(tokens),
                                  "valid_hex_values": all(len(t.get("value", "")) == 7 and t["value"].startswith("#") for t in tokens),
                                  "contrast_values_present": all(isinstance(t.get("contrast_on_page"), (int, float)) for t in tokens)},
        "motion_interaction_suitability": {"state": "presence_only",
                                           "section_present": bool(output.get("motion_interaction_3d"))},
        "industry_relevance": {"state": "input_traceable", "industry": brief["brand"]["industry"],
                               "sector_evidence_claimed": False},
        "accessibility": {"state": "presence_only", "guidance_present": bool(output.get("accessibility_performance")),
                          "conformance_claimed": False},
        "originality_and_variety": {"state": "human_review_required"},
        "implementation_value": {"state": "presence_only", "page_count": len(pages),
                                 "technical_detail_present": bool(output.get("technical_implementation"))},
    }


def _variation(results):
    dimensions = ("palette", "typography", "pages", "direction")
    signatures = {}
    for row in results:
        output = row["output"]
        system = output["blueprint"]["design_system"]
        signatures[row["brief_id"]] = {
            "palette": {f"{t['role']}:{t['value']}" for t in system["color_tokens"]},
            "typography": {f"{t['role']}:{t['family']}:{t['weight']}" for t in system["typography_roles"]},
            "pages": {f"{p['name']}:{p['slug']}" for p in output["blueprint"]["pages"]},
            "direction": {output["selected_direction"]["name"]},
        }
    pairs = []
    ids = sorted(signatures)
    for index, first in enumerate(ids):
        for second in ids[index + 1:]:
            pair = {}
            for dimension in dimensions:
                left, right = signatures[first][dimension], signatures[second][dimension]
                pair[dimension] = len(left & right) / len(left | right) if left | right else 1.0
            pairs.append(pair)
    return {
        "pair_count": len(pairs),
        "mean_jaccard_similarity": {
            dimension: round(sum(pair[dimension] for pair in pairs) / len(pairs), 4)
            for dimension in dimensions
        },
        "interpretation": "Descriptive output similarity only. It does not grade appropriateness or originality.",
    }


def run():
    cases = _input_cases()
    INPUT.parent.mkdir(parents=True, exist_ok=True)
    INPUT.write_text(json.dumps({"schema_version": "m22_design_briefs.v1",
        "note": "Fictional internal scenarios. Names and business descriptions are not claims about real organizations.",
        "cases": cases}, indent=2) + "\n", encoding="utf-8")
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    results = []
    try:
        with Session(engine) as db:
            for brief_data in cases:
                request = CreativeBriefRequest(brand=brief_data["brand"])
                profile = understand_brand(request, db)
                recommendations = generate_creative_directions(profile, db)
                selected_id = recommendations.comparison.recommended_direction_id or recommendations.directions[0].direction_id
                if selected_id not in {direction.direction_id for direction in recommendations.directions}:
                    raise AssertionError("Engine recommended a direction that was not returned")
                built = build_website_blueprint(db=db, request=WebsiteBlueprintRequest(
                    brand=request.brand, available_directions=recommendations.directions,
                    selected_direction_id=selected_id, additional_instructions=brief_data["functional_requirements"]))
                result = built.model_dump(mode="json")
                if result["selected_direction"]["direction_id"] != selected_id:
                    raise AssertionError("Blueprint did not preserve the selected direction")
                results.append({"brief_id": brief_data["id"], "selected_direction_id": selected_id,
                    "output": result, "evaluation": {
                        "automated_checks": _automated_checks(brief_data, result),
                        "human_scores_1_to_10": {dimension: None for dimension in DIMENSIONS},
                        "human_rationales": {dimension: None for dimension in DIMENSIONS},
                        "human_review_status": "pending",
                    }})
    finally:
        engine.dispose()
    digest = hashlib.sha256(INPUT.read_bytes()).hexdigest()
    direction_counts = Counter(result["output"]["selected_direction"]["name"] for result in results)
    for result in results:
        name = result["output"]["selected_direction"]["name"]
        result["evaluation"]["automated_checks"]["originality_and_variety"] = {
            "state": "descriptive_only", "selected_direction_name": name,
            "same_direction_count_across_briefs": direction_counts[name],
            "human_judgment_required": True,
        }
    OUTPUT.write_text(json.dumps({"schema_version": "m22_design_benchmark_report.v1",
        "input_file": str(INPUT.relative_to(ROOT)), "input_sha256": digest,
        "case_count": len(results), "knowledge_state": "empty isolated database; no approved records loaded",
        "score_policy": "Automated checks are structural only. Subjective quality scores remain null until independent human review.",
        "dimensions": list(DIMENSIONS), "distinct_direction_names": len(direction_counts),
        "direction_counts": dict(direction_counts), "variation_analysis": _variation(results),
        "results": results}, indent=2) + "\n", encoding="utf-8")
    print(f"Generated {len(results)} brief outputs at {OUTPUT}")


if __name__ == "__main__":
    run()
