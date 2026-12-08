import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.creative_engine.evidence import retrieve_evidence
from app.creative_engine.schemas import CreativeBriefRequest
from app.creative_engine.service import understand_brand
from app.db import Base
from app.models import KnowledgeItem, Source


class CreativeEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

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
