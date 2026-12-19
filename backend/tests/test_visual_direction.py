import unittest

import test_typography_engine as typography
from app.models import Source
from app.visual_intelligence.direction import DirectionRequest, recommend_direction
from test_visual_components import component_data, interaction_data
from visual_fixtures import approve, layout, palette, typed


class DirectionTests(unittest.TestCase):
    setUp = typography.EngineTypographyTests.setUp
    tearDown = typography.EngineTypographyTests.tearDown
    payload = typography.EngineTypographyTests.payload
    create = typography.EngineTypographyTests.create
    setup_classes = typography.EngineTypographyTests.setup_classes
    family = typography.EngineTypographyTests.family
    setup_families = typography.EngineTypographyTests.setup_families
    payload_request = typography.EngineTypographyTests.payload_request

    def request_data(self):
        return DirectionRequest(context={"business_category": "education", "business_description": "Fictional school",
            "purpose": "editorial", "audience": ["readers"], "personality": ["calm"]},
            primary_conversion="Request information", component_types=["button"],
            capabilities={"supported": ["colour-tokens", "art-direction", "component-patterns",
                "grid-layout", "responsive-layout", "collapsible-navigation"]}, typography=self.payload_request())

    def visual_data(self):
        source = Source(name="Synthetic visual", url="https://example.org/visual")
        self.db.add(source)
        self.db.commit()
        self.setup_families()
        colour = approve(self.db, source, palette())
        spatial = approve(self.db, source, layout())
        art = typed("art_direction", "art-direction", {"categories": ["illustration"], "lighting": "soft",
            "perspective": "eye-level", "depth": "flat", "colour_treatment": "Restrained",
            "background": "Plain", "sequencing": ["Context before detail"],
            "palette_id": colour.id, "layout_id": spatial.id})
        art = approve(self.db, source, art)
        interaction = approve(self.db, source, interaction_data())
        component = approve(self.db, source, component_data(interaction_id=interaction.id))
        return source, colour, spatial, art, component

    def test_missing_context_and_capabilities(self):
        self.assertEqual(recommend_direction(self.db, DirectionRequest(context={})).status, "insufficient_request_context")
        request = self.request_data()
        request.capabilities.supported = []
        self.assertEqual(recommend_direction(self.db, request).status, "capability_limited")

    def test_partial_and_deterministic(self):
        self.setup_families()
        result = recommend_direction(self.db, self.request_data())
        self.assertEqual(result.status, "insufficient_approved_knowledge")
        self.assertIn("colour_palette", result.missing)
        self.assertIsNone(result.selected)

    def test_complete_and_alternatives(self):
        source, colour, spatial, art, component = self.visual_data()
        approve(self.db, source, palette("Second synthetic palette"))
        # The art direction explicitly references the first palette.
        request = self.request_data()
        result = recommend_direction(self.db, request)
        self.assertEqual(result.status, "recommended", result.model_dump_json()[:500])
        self.assertEqual(result.selected.palette.record_id, colour.id)
        self.assertTrue(result.conflicts)
        self.assertEqual(result.selected.typography.status, "recommended")
        self.assertEqual(result.model_dump_json(), recommend_direction(self.db, request).model_dump_json())

    def test_multiple_compatible_directions(self):
        source, colour, spatial, art, component = self.visual_data()
        second = approve(self.db, source, palette("Second synthetic palette"))
        other = typed("art_direction", "art-direction", {"categories": ["illustration"], "lighting": "soft",
            "perspective": "eye-level", "depth": "flat", "colour_treatment": "Restrained",
            "background": "Plain", "sequencing": ["Context before detail"],
            "palette_id": second.id, "layout_id": spatial.id}, "Second synthetic art")
        approve(self.db, source, other)
        result = recommend_direction(self.db, self.request_data())
        self.assertEqual(result.status, "recommended")
        self.assertEqual(len(result.alternatives), 1)
        self.assertNotEqual(result.selected.id, result.alternatives[0].id)

    def test_conflicts_and_restrictions(self):
        self.visual_data()
        request = self.request_data()
        request.forbidden_colours = ["#111111"]
        result = recommend_direction(self.db, request)
        self.assertEqual(result.status, "no_eligible_candidates")
        self.assertTrue(any("forbidden-colours" in c for c in result.conflicts))
        request.forbidden_colours = []
        request.context.restrictions = ["Do not use unverified assets"]
        self.assertEqual(recommend_direction(self.db, request).status, "policy_restricted")

    def test_blueprint_opt_in_and_authentication(self):
        from app.creative_engine.schemas import BrandBrief, WebsiteBlueprintRequest
        from app.creative_engine.blueprint import build_website_blueprint
        from app.creative_engine.service import understand_brand
        from app.creative_engine.reasoning import generate_creative_directions
        from app.creative_engine.schemas import CreativeBriefRequest
        brand = BrandBrief(name="Example", business_description="Fictional school", industry="education",
                           target_audience=["readers"], brand_personality=["calm"], desired_action="Request information")
        profile = understand_brand(CreativeBriefRequest(brand=brand), self.db)
        direction = generate_creative_directions(profile, self.db).directions[0].direction_id
        request = WebsiteBlueprintRequest(brand=brand, selected_direction_id=direction,
                                          visual_intelligence=self.request_data())
        result = build_website_blueprint(request, self.db)
        self.assertIsNotNone(result.visual_intelligence)
        from fastapi.testclient import TestClient
        from app.main import app
        client = TestClient(app)
        self.assertEqual(client.post("/api/v1/creative/blueprint", json=request.model_dump(mode="json")).status_code, 401)
        self.assertEqual(client.post("/api/v1/visual/directions", json=self.request_data().model_dump(mode="json")).status_code, 401)
