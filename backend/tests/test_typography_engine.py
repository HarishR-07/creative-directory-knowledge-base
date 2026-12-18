import unittest
import json
from sqlalchemy import create_engine
from unittest.mock import patch

from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from app.db import Base
from app.models import Source
from app.schemas import ReviewDecision

from app.creative_engine.schemas import BrandBrief, WebsiteBlueprintRequest
from app.creative_engine.typography import request_from_brief, request_typography
from app.creative_engine.typography_contracts import EngineCapabilities, EngineTypographyRequest, EngineTypographyResponse
from app.typography_intelligence.contracts import RecommendationRequest
from app.typography_intelligence.eligibility import EvaluationOptions
import test_typography_intelligence_evaluation as fixtures


class EngineTypographyTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        self.source = Source(name="Synthetic", url="https://example.org/typography")
        self.db.add(self.source)
        self.db.commit()
        self.examples = json.loads(fixtures.EXAMPLES.read_text(encoding="utf-8"))
        self.approval = ReviewDecision(status="approved", note="Inspected synthetic evidence",
            source_inspected=True, claim_supported=True, classification_appropriate=True, limitations_accurate=True)
        self.options = EvaluationOptions(supported_formats=["woff2"], deployment="self_hosted")
        self.request = RecommendationRequest(website_purpose="editorial", usage={"commercial": True},
            required_scripts=["Latn"], required_languages=["en"])
    tearDown = fixtures.TypographyEvaluationTests.tearDown
    payload = fixtures.TypographyEvaluationTests.payload
    create = fixtures.TypographyEvaluationTests.create
    setup_classes = fixtures.TypographyEvaluationTests.setup_classes
    family = fixtures.TypographyEvaluationTests.family
    setup_families = fixtures.TypographyEvaluationTests.setup_families

    def payload_request(self, **changes):
        caps = EngineCapabilities(formats=["woff2"], weights=[400], variable_fonts=True,
            scripts=["Latn"], fluid_sizes=True, breakpoints=True, token_output=True, css_properties=True,
            generic_fallbacks=True, script_fallbacks=True, relative_units=True, text_resize=True,
            spacing_overrides=True)
        return EngineTypographyRequest(context=self.request, capabilities=caps,
            evaluation=EvaluationOptions(deployment="self_hosted"), **changes)

    def test_empty_and_invalid_capabilities(self):
        result = request_typography(self.db, self.payload_request())
        self.assertEqual(result.status, "insufficient_approved_knowledge")
        self.assertIsNone(result.tokens)
        p = self.payload_request()
        p.capabilities.variable_fonts = False
        p.evaluation.heading.kind = "variable"
        result = request_typography(self.db, p)
        self.assertEqual(result.capability_state, "requires_new_capability")
        self.assertEqual(result.status, "policy_restricted")

    def test_tokens_css_and_determinism(self):
        self.setup_families()
        p = self.payload_request()
        a = request_typography(self.db, p)
        self.assertEqual(a.status, "recommended", a.issues)
        self.assertIsNotNone(a.tokens)
        self.assertIsNone(a.css)
        self.assertEqual(a.model_dump_json(), request_typography(self.db, p).model_dump_json())
        p.output_format = "css"
        css = request_typography(self.db, p)
        self.assertIsNone(css.tokens)
        self.assertIn("--type-h1-size", css.css)
        self.assertIn("clamp(", css.css)
        self.assertNotIn("@font-face", css.css)
        self.assertEqual(EngineTypographyResponse.model_validate_json(css.model_dump_json()), css)

    def test_capability_negotiation(self):
        self.setup_families()
        p = self.payload_request()
        p.capabilities.scripts = []
        self.assertEqual(request_typography(self.db, p).capability_state, "requires_new_capability")
        p = self.payload_request()
        p.capabilities.weights = [700]
        self.assertEqual(request_typography(self.db, p).status, "policy_restricted")
        p = self.payload_request()
        p.capabilities.css_properties = False
        p.output_format = "css"
        self.assertEqual(request_typography(self.db, p).status, "policy_restricted")
        p = self.payload_request()
        p.capabilities.spacing_overrides = False
        self.assertEqual(request_typography(self.db, p).status, "policy_restricted")

    def test_unknown_license_and_failure_are_safe(self):
        self.setup_classes()
        self.family("Unknown", mutate=lambda p: p["assets"][0]["licensing"].update(website={"state": "unknown"}))
        result = request_typography(self.db, self.payload_request())
        self.assertEqual(result.status, "insufficient_approved_knowledge")
        self.assertIsNone(result.tokens)
        with patch("app.creative_engine.typography.build_typography_system",
                   side_effect=OperationalError("internal", {}, Exception("private"))):
            result = request_typography(self.db, self.payload_request())
        self.assertNotIn("private", result.model_dump_json())

    def test_versions_and_brief_mapping(self):
        p = self.payload_request()
        with self.assertRaises(ValueError):
            EngineTypographyRequest.model_validate({**p.model_dump(), "schema_version": "future.v9"})
        brand = BrandBrief(name="Example", business_description="Fictional studio", industry="studio",
                           target_audience=["readers"], brand_personality=["quiet"])
        p.context = RecommendationRequest()
        mapped = request_from_brief(brand, p)
        self.assertEqual(mapped.context.organization_type, "studio")
        self.assertEqual(mapped.context.audience, ["readers"])
        self.assertIsNone(mapped.context.usage.commercial)
        with self.assertRaises(ValueError):
            WebsiteBlueprintRequest(brand=brand, typography_intelligence={"schema_version": "bad"})

    def test_blueprint_opt_in_preserves_legacy_shape(self):
        from app.creative_engine.blueprint import build_website_blueprint
        from app.creative_engine.service import understand_brand
        from app.creative_engine.reasoning import generate_creative_directions
        from app.creative_engine.schemas import CreativeBriefRequest
        brand = BrandBrief(name="Example", business_description="A fictional studio", industry="design",
                           target_audience=["readers"], objectives=["Explain services"])
        profile = understand_brand(CreativeBriefRequest(brand=brand), self.db)
        direction = generate_creative_directions(profile, self.db).directions[0].direction_id
        legacy = build_website_blueprint(WebsiteBlueprintRequest(brand=brand, selected_direction_id=direction), self.db)
        self.assertIsNone(legacy.typography_intelligence)
        result = build_website_blueprint(WebsiteBlueprintRequest(brand=brand, selected_direction_id=direction,
            typography_intelligence=self.payload_request()), self.db)
        self.assertEqual(result.typography_intelligence.status, "insufficient_approved_knowledge")

    def test_blueprint_projects_only_validated_success(self):
        from app.creative_engine.blueprint import build_website_blueprint
        from app.creative_engine.service import understand_brand
        from app.creative_engine.reasoning import generate_creative_directions
        from app.creative_engine.schemas import CreativeBriefRequest
        self.setup_families()
        brand = BrandBrief(name="Example", business_description="Fictional studio", industry="design")
        profile = understand_brand(CreativeBriefRequest(brand=brand), self.db)
        direction = generate_creative_directions(profile, self.db).directions[0].direction_id
        result = build_website_blueprint(WebsiteBlueprintRequest(brand=brand, selected_direction_id=direction,
            typography_intelligence=self.payload_request()), self.db)
        self.assertEqual(result.typography_intelligence.status, "recommended")
        self.assertEqual(len(result.blueprint.typography_system), 17)
        self.assertEqual(result.blueprint.design_system.typography_roles[0].family, "Heading family")

    def test_authenticated_endpoint_and_validation(self):
        from fastapi.testclient import TestClient
        from app.main import app
        from app.auth import require_admin
        from app.db import get_db
        client = TestClient(app)
        payload = self.payload_request().model_dump(mode="json")
        self.assertEqual(client.post("/api/v1/creative/typography", json=payload).status_code, 401)
        app.dependency_overrides[require_admin] = lambda: "test-admin"
        def test_db():
            with Session(self.engine) as db:
                yield db
        app.dependency_overrides[get_db] = test_db
        try:
            self.assertEqual(client.post("/api/v1/creative/typography", json=payload).json()["status"],
                             "insufficient_approved_knowledge")
            self.assertEqual(client.post("/api/v1/creative/typography",
                json={**payload, "schema_version": "future.v9"}).status_code, 422)
        finally:
            app.dependency_overrides.pop(require_admin, None)
            app.dependency_overrides.pop(get_db, None)


if __name__ == "__main__":
    unittest.main()
