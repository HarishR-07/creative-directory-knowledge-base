import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.creative_engine.blueprint import BlueprintInputMismatch, build_website_blueprint
from app.creative_engine.reasoning import generate_creative_directions
from app.creative_engine.schemas import BrandBrief, CreativeBriefRequest, WebsiteBlueprintRequest
from app.creative_engine.service import understand_brand
from app.db import Base


class M22BlueprintFlowTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        self.brand = BrandBrief(name="M22 Test Studio", industry="architecture",
            business_description="A small architecture studio presenting adaptive reuse projects.",
            target_audience=["property owners"], objectives=["Present projects and receive enquiries"],
            desired_action="Discuss a project", brand_personality=["measured", "contemporary"])

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_selected_direction_is_used_in_blueprint_and_json_contract(self):
        profile = understand_brand(CreativeBriefRequest(brand=self.brand), self.db)
        directions = generate_creative_directions(profile, self.db)
        selected = directions.directions[-1]
        result = build_website_blueprint(WebsiteBlueprintRequest(
            brand=self.brand, selected_direction_id=selected.direction_id), self.db)
        self.assertEqual(result.selected_direction.direction_id, selected.direction_id)
        self.assertEqual(result.blueprint.visual_strategy["selected_direction_id"], selected.direction_id)
        self.assertTrue(result.blueprint.pages)
        self.assertTrue(result.blueprint.design_system.color_tokens)

    def test_unknown_direction_is_rejected(self):
        with self.assertRaises(BlueprintInputMismatch):
            build_website_blueprint(WebsiteBlueprintRequest(
                brand=self.brand, selected_direction_id="not-generated-for-this-brief"), self.db)


if __name__ == "__main__":
    unittest.main()
