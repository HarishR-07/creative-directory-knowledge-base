import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import Session, sessionmaker

from app.creative_engine.evidence import retrieve_evidence
from app.creative_engine.schemas import CreativeBriefRequest, CreativeBlueprint, validate_blueprint_evidence
from app.creative_engine.service import understand_brand
from app.creative_engine.providers import ProviderUnavailable
from app.db import Base, get_db
from app.main import app
from app.models import KnowledgeItem, Source


class CreativeEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        self.sessions = sessionmaker(bind=self.engine)

        def override_db():
            session = self.sessions()
            try:
                yield session
            finally:
                session.close()

        app.dependency_overrides[get_db] = override_db
        self.client = TestClient(app)

    def tearDown(self):
        self.db.close()
        self.engine.dispose()
        app.dependency_overrides.pop(get_db, None)

    def test_mock_profile_labels_user_facts_and_missing_fields(self):
        request = CreativeBriefRequest.model_validate({"brand": {
            "name": "Northstar", "business_description": "Independent furniture maker"
        }})
        profile = understand_brand(request)
        self.assertTrue(all(claim.origin == "user_provided" for claim in profile.claims))
        self.assertIn("target_audience", profile.missing_information)
        self.assertEqual(profile.assumptions, [])

    def test_evidence_excludes_pending_and_carries_source_metadata(self):
        source = Source(name="Reviewed guide", url="https://example.test/guide", license="CC BY 4.0", repository_revision="abc123")
        approved = KnowledgeItem(title="Accessible navigation", normalized_title="accessible navigation", knowledge_type="curated", category="accessibility", summary="Navigation guidance.", review_status="approved", source=source)
        pending = KnowledgeItem(title="Pending navigation", normalized_title="pending navigation", knowledge_type="ai_draft", category="accessibility", summary="Unreviewed claim.", review_status="pending_review")
        self.db.add_all([approved, pending])
        self.db.commit()

        evidence = retrieve_evidence(self.db, ["accessible navigation"])
        self.assertEqual([item["knowledge_item_id"] for item in evidence["items"]], [approved.id])
        self.assertEqual(evidence["items"][0]["source"]["repository_revision"], "abc123")

    def test_retrieval_cap_is_bounded(self):
        with self.assertRaises(ValueError):
            retrieve_evidence(self.db, ["ux"], limit_per_query=11)

    def test_blueprint_validator_rejects_unknown_citations(self):
        raw = {"schema_version": "creative_blueprint.v1", "executive_concept": "Concept",
               "brand_analysis": [{"decision": "Positioning", "rationale": "Fit", "evidence_ids": ["missing"], "origin": "knowledge_supported"}],
               "design_direction": [{"decision": "Direction", "rationale": "Fit", "origin": "interpretation"}],
               "color_system": [{"decision": "Color", "rationale": "Fit", "origin": "interpretation"}],
               "typography": [{"decision": "Type", "rationale": "Fit", "origin": "interpretation"}],
               "pages": ["Home"], "navigation": {"decision": "Header", "rationale": "Fit", "origin": "interpretation"},
               "homepage_sections": [{"title": "Hero", "purpose": "Orient visitors", "content_direction": "Clear promise"}],
               "inner_page_concepts": [{"decision": "About", "rationale": "Explain the business", "origin": "interpretation"}],
               "ux_conversion": [{"decision": "CTA", "rationale": "Direct next step", "origin": "interpretation"}],
               "content_direction": [{"decision": "Voice", "rationale": "Reflect supplied brief", "origin": "interpretation"}],
               "imagery_direction": [{"decision": "Photography", "rationale": "Show product", "origin": "interpretation"}],
               "accessibility": ["Keyboard operable"], "responsive_behavior": ["Single column on narrow screens"],
               "technical_stack": [{"decision": "Static first", "rationale": "Low complexity", "origin": "interpretation"}],
               "performance": ["Optimize images"], "implementation_instructions": ["Build semantic HTML"], "master_prompt": "Build this site."}
        blueprint = CreativeBlueprint.model_validate(raw)
        with self.assertRaises(ValueError):
            validate_blueprint_evidence(blueprint, set())

    def test_api_blueprint_preview_returns_complete_stateless_response(self):
        payload = {"brand": {"name": "Northstar", "business_description": "Independent furniture maker",
                             "target_audience": ["Homeowners"], "objectives": ["Generate enquiries"],
                             "desired_action": "Request a consultation", "website_url": "http://127.0.0.1:9/private"}}
        response = self.client.post("/api/v1/creative/blueprint-preview", json=payload)
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["schema_version"], "creative_blueprint.v1")
        self.assertIn("brand_profile", body)
        self.assertIn("missing_information", body)
        self.assertIn("assumptions", body)
        self.assertIn("evidence", body)
        blueprint = body["blueprint"]
        expected = {"executive_concept", "brand_analysis", "design_direction", "color_system", "typography", "pages", "navigation", "homepage_sections", "inner_page_concepts", "ux_conversion", "content_direction", "imagery_direction", "accessibility", "responsive_behavior", "technical_stack", "performance", "implementation_instructions", "master_prompt"}
        self.assertTrue(expected.issubset(blueprint))
        self.assertEqual(self.db.query(KnowledgeItem).count(), 0)
        self.assertEqual(self.db.query(Source).count(), 0)

    def test_api_rejects_incomplete_and_extra_input(self):
        missing = self.client.post("/api/v1/creative/blueprint-preview", json={"brand": {"name": "Northstar"}})
        self.assertEqual(missing.status_code, 422)
        extra = self.client.post("/api/v1/creative/blueprint-preview", json={"brand": {"name": "Northstar", "business_description": "Maker", "unknown": True}})
        self.assertEqual(extra.status_code, 422)

    def test_api_excludes_unapproved_evidence_and_preserves_approved_citations(self):
        source = Source(name="Trusted source", url="https://example.test", license="CC BY 4.0")
        approved = KnowledgeItem(title="Accessible navigation", normalized_title="accessible navigation", knowledge_type="curated", category="accessibility", summary="Keyboard navigation guidance", review_status="approved", source=source)
        pending = KnowledgeItem(title="Unreviewed accessibility", normalized_title="unreviewed accessibility", knowledge_type="ai_draft", category="accessibility", summary="unreviewed", review_status="pending_review")
        self.db.add_all([approved, pending])
        self.db.commit()
        response = self.client.post("/api/v1/creative/blueprint-preview", json={"brand": {"name": "Northstar", "business_description": "Accessible navigation service"}})
        self.assertEqual(response.status_code, 200)
        ids = {item["knowledge_item_id"] for item in response.json()["evidence"]}
        self.assertIn(approved.id, ids)
        self.assertNotIn(pending.id, ids)

    def test_api_provider_unavailable_is_sanitized(self):
        with patch("app.main.build_blueprint_preview", side_effect=ProviderUnavailable("sensitive provider detail")):
            response = self.client.post("/api/v1/creative/blueprint-preview", json={"brand": {"name": "Northstar", "business_description": "Maker"}})
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"], {"code": "creative_provider_unavailable"})
        self.assertNotIn("sensitive", response.text)
