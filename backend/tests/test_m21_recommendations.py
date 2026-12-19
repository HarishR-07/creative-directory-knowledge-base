import unittest
from fastapi.testclient import TestClient

from app.creative_engine.blueprint import build_website_blueprint
from app.creative_engine.schemas import WebsiteBlueprintRequest, CreativeBriefRequest
from app.creative_engine.service import understand_brand
from app.creative_engine.reasoning import generate_creative_directions
from app.db import get_db
from app.main import app
from visual_fixtures import database


class RecommendationTests(unittest.TestCase):
    def test_blueprint_api_exposes_provisional_quality(self):
        engine, db, _ = database()
        try:
            app.dependency_overrides[get_db] = lambda: db
            with TestClient(app) as client:
                brand = {"name": "Studio", "industry": "architecture",
                         "business_description": "Architecture studio"}
                directions = client.post("/api/v1/creative/directions", json={"brand": brand}).json()
                response = client.post("/api/v1/creative/blueprint", json={
                    "brand": brand, "selected_direction_id": directions["directions"][0]["direction_id"]})
                self.assertEqual(response.status_code, 200)
                quality = response.json()["quality_assessment"]
                self.assertNotEqual(quality["status"], "evidence_backed")
                self.assertEqual(quality["directly_supported_count"], 0)
                self.assertTrue(quality["unsupported_decisions"])
        finally:
            app.dependency_overrides.pop(get_db, None)
            db.close()
            engine.dispose()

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
                self.assertEqual(system.decisions["layout"].recommendation, system.layout_tokens["context_composition"])
                self.assertEqual(system.decisions["visual_assets"].recommendation, system.visual_asset_guidance["recommendation"])
                self.assertIn("brand.industry", system.decisions["color"].source_attributes)
                self.assertIn("industry", system.decisions["color"].recommendation)
                self.assertTrue(all(not decision.evidence_ids for decision in system.decisions.values()))
                self.assertIn("Verify", system.typography_roles[0].licensing)
                results.append((system.layout_tokens["context_composition"],
                                system.typography_roles[0].family,
                                system.visual_asset_guidance["recommendation"]))
            self.assertEqual(len(set(results)), 3)
        finally:
            db.close()
            engine.dispose()
