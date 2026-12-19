import unittest

from app.creative_engine.blueprint import build_website_blueprint
from app.creative_engine.schemas import WebsiteBlueprintRequest, CreativeBriefRequest
from app.creative_engine.service import understand_brand
from app.creative_engine.reasoning import generate_creative_directions
from visual_fixtures import database


class RecommendationTests(unittest.TestCase):
    def test_priority_briefs_have_distinct_provisional_plans(self):
        engine, db, _ = database()
        try:
            results = []
            for industry in ("architecture", "B2B SaaS", "boutique resort"):
                request = WebsiteBlueprintRequest(brand={"name": industry, "industry": industry,
                    "business_description": industry + " business", "desired_action": "Contact us"})
                profile = understand_brand(CreativeBriefRequest(brand=request.brand), db)
                directions = generate_creative_directions(profile, db)
                request.selected_direction_id = directions.directions[0].direction_id
                response = build_website_blueprint(request, db)
                system = response.blueprint.design_system
                self.assertNotEqual(response.quality_assessment.status, "evidence_backed")
                self.assertEqual(response.quality_assessment.directly_supported_count, 0)
                self.assertIn("context_composition", system.layout_tokens)
                self.assertIn("Verify", system.typography_roles[0].licensing)
                results.append((system.layout_tokens["context_composition"],
                                system.typography_roles[0].family,
                                system.visual_asset_guidance["recommendation"]))
            self.assertEqual(len(set(results)), 3)
        finally:
            db.close()
            engine.dispose()
