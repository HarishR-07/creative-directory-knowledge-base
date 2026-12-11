import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.creative_engine.blueprint import _validate_blueprint, build_website_blueprint
from app.creative_engine.evaluation import (
    CONTRASTIVE_BLUEPRINT_PAIRS,
    INDUSTRY_BLUEPRINT_CASES,
    evaluate_industry_blueprints,
    evaluate_real_brand_strategies,
)
from app.creative_engine.strategy import derive_website_strategy
from app.creative_engine.industry_intelligence import classify_industry, resolve_industry_plan
from app.creative_engine.schemas import WebsiteBlueprintRequest
from app.creative_engine.reasoning import generate_creative_directions
from app.creative_engine.schemas import CreativeBriefRequest
from app.creative_engine.service import understand_brand
from app.db import Base


class IndustryIntelligenceTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_initial_industry_coverage_and_provenance_are_explicit(self):
        categories = {
            "Healthcare", "Education", "Hospitality", "Luxury watches", "Consumer ecommerce",
            "B2B SaaS", "Professional services", "Real estate", "Nonprofit",
            "Creative agency", "Local service", "Subscription",
        }
        plans = {resolve_industry_plan(value)["category"] for value in categories}
        self.assertEqual(len(plans), 12)
        self.assertEqual(classify_industry("Healthcare")[1], "user_provided")
        self.assertEqual(classify_industry(None, "A dental clinic")[1], "system_inference")
        self.assertEqual(classify_industry("Watches", "Affordable mass-market watch retailer")[0], "consumer_ecommerce")
        self.assertEqual(classify_industry("Watches", "Luxury watch brand")[0], "premium_products")
        self.assertIsNone(resolve_industry_plan(None, "A business"))

    def test_contrastive_complete_blueprints_cover_all_cases(self):
        report = evaluate_industry_blueprints(self.db)
        self.assertEqual(report["case_count"], 20)
        self.assertEqual(len(report["industry_categories"]), 12)
        self.assertEqual(len(CONTRASTIVE_BLUEPRINT_PAIRS), 5)
        self.assertEqual(report["failed_cases"], [])
        self.assertEqual(report["failed_contrasts"], [])
        self.assertEqual(report["passed_contrasts"], 5)
        for row in report["results"]:
            self.assertTrue(row["checks"]["unique_page_slugs"], row["case_id"])

    def test_business_model_changes_page_and_section_architecture(self):
        cases = {case["id"]: case for case in INDUSTRY_BLUEPRINT_CASES}
        def build(case_id):
            case = cases[case_id]
            brief = {"name": case_id, "industry": case["industry"], "business_model": case["model"],
                     "business_description": case["description"], "target_audience": case["audience"],
                     "objectives": case["goal"]}
            if case["action"]:
                brief["desired_action"] = case["action"]
            profile = understand_brand(CreativeBriefRequest.model_validate({"brand": brief}), self.db)
            selected_direction_id = generate_creative_directions(profile, self.db).directions[0].direction_id
            request = WebsiteBlueprintRequest.model_validate({"brand": brief, "selected_direction_id": selected_direction_id})
            return build_website_blueprint(request, self.db).blueprint
        for left, right in CONTRASTIVE_BLUEPRINT_PAIRS:
            a, b = build(left), build(right)
            self.assertNotEqual([(p.slug, [s.name for s in p.sections]) for p in a.pages],
                                [(p.slug, [s.name for s in p.sections]) for p in b.pages], (left, right))

    def test_sparse_brief_preserves_unknown_audience_and_action(self):
        case = next(item for item in INDUSTRY_BLUEPRINT_CASES if item["id"] == "healthcare-sparse")
        request = WebsiteBlueprintRequest.model_validate({"brand": {"name": case["id"],
            "industry": case["industry"], "business_model": case["model"],
            "business_description": case["description"]}, "selected_direction_id": "care-pathway"})
        response = build_website_blueprint(request, self.db)
        attributes = {item.attribute: item for item in response.brand_profile.attributes}
        self.assertIsNone(attributes["target_audience"].value)
        self.assertIsNone(attributes["desired_user_action"].value)
        self.assertTrue(response.blueprint.completeness["missing_information"])

    def test_b2b_audience_changes_direction_and_page_sections(self):
        def build(audience):
            brief = {"name": "Synthetic enterprise software", "industry": "B2B SaaS",
                     "business_model": "Enterprise sales", "business_description": "Cybersecurity SaaS",
                     "target_audience": [audience], "objectives": ["Request a demo"],
                     "desired_action": "Request a demo"}
            profile = understand_brand(CreativeBriefRequest.model_validate({"brand": brief}), self.db)
            direction = generate_creative_directions(profile, self.db).directions[0]
            result = build_website_blueprint(WebsiteBlueprintRequest.model_validate(
                {"brand": brief, "selected_direction_id": direction.direction_id}), self.db)
            page = next(page for page in result.blueprint.pages if page.slug == "/product")
            return result.selected_direction.direction_id, [section.name for section in page.sections]

        technical = build("Developers and technical evaluators")
        executive = build("Executives and procurement leaders")
        self.assertNotEqual(technical[0], executive[0])
        self.assertNotEqual(technical[1], executive[1])

    def test_real_brand_contrasts_detect_strategy_and_architecture_changes(self):
        report = evaluate_real_brand_strategies(self.db)
        self.assertEqual(report["case_count"], 8)
        self.assertEqual(report["passed_cases"], 8)
        self.assertEqual(report["failed_cases"], [])
        self.assertEqual(report["human_evaluation"], "pending_independent_review")
        for case_id, case in report["cases"].items():
            with self.subTest(case=case_id):
                self.assertTrue(all(case["checks"].values()), case["checks"])
                self.assertTrue(case["input"])
                self.assertTrue(case["profile"]["attributes"])
                self.assertGreaterEqual(len(case["directions"]["directions"]), 2)
                self.assertEqual(case["blueprint"]["visual_strategy"]["selected_direction_id"],
                                 case["selected_direction"]["direction_id"])
                self.assertEqual(case["design_system"]["visual_asset_guidance"]["direction"],
                                 case["selected_direction"]["imagery_approach"])
                self.assertTrue(case["unknowns"])
        self.assertEqual([item["case_ids"] for item in report["contrasts"]],
                         [["linear", "atlassian-jira"], ["duolingo", "coursera"]])
        for contrast in report["contrasts"]:
            self.assertTrue(contrast["passed"], contrast)
            self.assertTrue(contrast["dimensions"]["page_selection"])
            self.assertTrue(contrast["dimensions"]["section_selection"])
            self.assertTrue(contrast["dimensions"]["interaction_requirements"])
            self.assertTrue(contrast["dimensions"]["design_system_decisions"])
        self.assertFalse(report["contrasts"][0]["dimensions"]["conversion_strategy"])
        self.assertTrue(report["contrasts"][1]["dimensions"]["conversion_strategy"])

    def test_real_brand_report_is_repeatable(self):
        first = evaluate_real_brand_strategies(self.db)
        second = evaluate_real_brand_strategies(self.db)
        def projection(report):
            return {
                "checks": {key: value["checks"] for key, value in report["cases"].items()},
                "directions": {key: [item["direction_id"] for item in value["directions"]["directions"]]
                               for key, value in report["cases"].items()},
                "pages": {key: [(page["slug"], [section["name"] for section in page["sections"]])
                                for page in value["blueprint"]["pages"]]
                          for key, value in report["cases"].items()},
                "contrasts": report["contrasts"],
            }
        self.assertEqual(projection(first), projection(second))

    def test_counterfactual_strategy_sensitivity(self):
        def strategy(**changes):
            brief = {"name": "Synthetic platform", "industry": "B2B SaaS",
                     "business_description": "Hosted personal notes",
                     "business_model": "Subscription software", "target_audience": ["Technical practitioners"],
                     "products_services": ["Simple note-taking tool"], "objectives": ["Explore the product"],
                     "desired_action": "Explore the product"}
            brief.update(changes)
            profile = understand_brand(CreativeBriefRequest.model_validate({"brand": brief}), self.db)
            return derive_website_strategy(profile)

        baseline = strategy()
        audience_changed = strategy(target_audience=["Executives and procurement leaders"])
        model_changed = strategy(business_model="Enterprise sales")
        goal_changed = strategy(objectives=["Request a consultation"], desired_action="Request a consultation")
        complexity_changed = strategy(business_description="Complex API infrastructure with integrations and configuration")
        trust_changed = strategy(business_description="Financial security and payment infrastructure")
        self.assertNotEqual(baseline.audience_emphasis.value, audience_changed.audience_emphasis.value)
        self.assertNotEqual(baseline.business_model.value, model_changed.business_model.value)
        self.assertNotEqual(baseline.journey.value, goal_changed.journey.value)
        self.assertNotEqual(baseline.product_complexity.value, complexity_changed.product_complexity.value)
        self.assertNotEqual(baseline.trust_requirement.value, trust_changed.trust_requirement.value)
        self.assertEqual(baseline.business_model.origin, "system_inference")
        self.assertEqual(baseline.primary_conversion.origin, "user_provided")
        self.assertTrue(baseline.business_model.source_attributes)

    def test_direction_snapshot_is_enforced_in_blueprint(self):
        case = INDUSTRY_BLUEPRINT_CASES[0]
        request = WebsiteBlueprintRequest.model_validate({"brand": {"name": case["id"],
            "industry": case["industry"], "business_description": case["description"],
            "business_model": case["model"], "target_audience": case["audience"],
            "objectives": case["goal"], "desired_action": case["action"]},
            "selected_direction_id": "care-pathway"})
        response = build_website_blueprint(request, self.db)
        response.blueprint.visual_strategy["selected_direction_id"] = "other-direction"
        with self.assertRaisesRegex(ValueError, "visual strategy"):
            _validate_blueprint(response.blueprint, set(), response.selected_direction.direction_id,
                                response.selected_direction)
        changed = response.blueprint.model_copy(deep=True)
        changed.visual_strategy["selected_direction_id"] = response.selected_direction.direction_id
        changed.visual_strategy["hierarchy"] = ["Contradictory layout that ignores the selected direction."]
        with self.assertRaisesRegex(ValueError, "hierarchy does not match"):
            _validate_blueprint(changed, set(), response.selected_direction.direction_id,
                                response.selected_direction)

    def test_selected_direction_changes_design_system_guidance(self):
        brand = {"name": "Learning platform", "industry": "Education",
                 "business_model": "Subscription", "business_description": "Online learning for working professionals",
                 "target_audience": ["Working professionals"], "objectives": ["Enroll in a course"],
                 "desired_action": "Enroll in a course"}
        profile = understand_brand(CreativeBriefRequest.model_validate({"brand": brand}), self.db)
        directions = generate_creative_directions(profile, self.db)
        self.assertNotEqual(directions.directions[0].imagery_approach, directions.directions[1].imagery_approach)
        responses = [build_website_blueprint(WebsiteBlueprintRequest.model_validate({
            "brand": brand, "brand_profile": profile,
            "available_directions": directions.directions,
            "selected_direction_id": direction.direction_id,
        }), self.db) for direction in directions.directions]
        self.assertGreaterEqual(len(responses), 2)
        for response in responses:
            design_system = response.blueprint.design_system
            self.assertEqual(design_system.visual_asset_guidance["direction"], response.selected_direction.imagery_approach)
            self.assertIn(response.selected_direction.imagery_approach,
                          design_system.decisions["visual_assets"].rationale)


if __name__ == "__main__":
    unittest.main()
