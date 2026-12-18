import unittest
from unittest.mock import patch

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db import Base
from app.models import AuditLog, DesignIntelligenceRecord, IndustryProfile, KnowledgeItem, ReviewHistory, Source, Technology
from app.review_service import ReviewError, apply_review, validate_evidence
from app.schemas import ReviewDecision


def approval():
    return ReviewDecision(status="approved", note="Checked the cited material", source_inspected=True,
                          claim_supported=True, classification_appropriate=True, limitations_accurate=True)


class ReviewServiceTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        self.source = Source(name="Reference", url="https://example.org/docs")
        self.db.add(self.source)
        self.db.flush()
        self.knowledge = KnowledgeItem(title="Keyboard navigation", normalized_title="keyboard navigation",
                                       category="accessibility", summary="Keyboard navigation supports access.",
                                       evidence_classification="design_pattern", source_id=self.source.id,
                                       source_locator="Section 1", review_status="pending_review")
        self.design = DesignIntelligenceRecord(domain="accessibility", title="Keyboard navigation",
                         normalized_title="keyboard navigation", source_id=self.source.id, review_status="pending_review",
                         record_data={"summary": "Keyboard navigation", "evidence_type": "design_pattern",
                                      "limitations": "Test with users", "source_urls": [self.source.url],
                                      "source_locator": "Section 1"})
        self.tech = Technology(name="Example", category="framework", source_id=self.source.id,
                         official_documentation_url=self.source.url, review_status="pending_research",
                         research_data={"summary": "Framework capabilities", "tradeoffs": "Assess bundle size",
                                        "evidence_type": "official_documentation_summary",
                                        "source_urls": [self.source.url], "source_locator": "API overview"})
        self.db.add_all([self.knowledge, self.design, self.tech])
        self.db.commit()

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_approvals_and_industry_reference(self):
        for kind, record in [("knowledge", self.knowledge), ("design", self.design), ("technology", self.tech)]:
            apply_review(self.db, kind, record, approval(), "reviewer")
            self.assertEqual(record.review_status, "approved")
        profile = IndustryProfile(name="Education", slug="education", review_status="pending_review",
                    profile_data={"scope": "Education navigation", "industry_category": "education",
                    "decision_patterns": [{"decision_category": "accessibility", "topic_terms": "keyboard navigation",
                    "recommendation": "Support keyboard navigation", "rationale": "Supports access",
                    "evidence_item_ids": [self.knowledge.id]}]})
        self.db.add(profile)
        self.db.commit()
        apply_review(self.db, "industry", profile, approval(), "reviewer")
        self.assertEqual(profile.review_status, "approved")
        self.assertEqual(len(self.db.scalars(select(AuditLog)).all()), 4)
        self.assertEqual(len(self.db.scalars(select(ReviewHistory)).all()), 1)

    def test_missing_and_invalid_evidence_remain_pending(self):
        self.design.record_data = {**self.design.record_data, "source_urls": ["https://other.example/docs"]}
        self.tech.official_documentation_url = "javascript:bad"
        self.knowledge.source_locator = ""
        for kind, record in [("knowledge", self.knowledge), ("design", self.design), ("technology", self.tech)]:
            with self.assertRaises(ReviewError):
                apply_review(self.db, kind, record, approval(), "reviewer")
            self.assertNotEqual(record.review_status, "approved")
        self.assertEqual(self.db.scalars(select(AuditLog)).all(), [])

    def test_draft_design_cannot_be_approved_as_researched(self):
        self.design.record_data = {**self.design.record_data, "evidence_type": "source_derived_draft"}
        with self.assertRaises(ReviewError):
            apply_review(self.db, "design", self.design, approval(), "reviewer")
        self.assertEqual(self.design.review_status, "pending_review")

    def test_confirmations_transitions_and_rollback(self):
        with self.assertRaises(ReviewError):
            apply_review(self.db, "knowledge", self.knowledge, ReviewDecision(status="approved", note="Missing checks"), "reviewer")
        with patch.object(self.db, "commit", side_effect=RuntimeError("simulated failure")):
            with self.assertRaises(RuntimeError):
                apply_review(self.db, "knowledge", self.knowledge, approval(), "reviewer")
        self.assertEqual(self.knowledge.review_status, "pending_review")
        self.assertEqual(self.db.scalars(select(ReviewHistory)).all(), [])
        self.assertEqual(self.db.scalars(select(AuditLog)).all(), [])
        apply_review(self.db, "knowledge", self.knowledge, ReviewDecision(status="research_required", note="Needs further research"), "reviewer")
        with self.assertRaises(ReviewError) as error:
            apply_review(self.db, "knowledge", self.knowledge, approval(), "reviewer")
        self.assertEqual(error.exception.status_code, 409)

    def test_industry_requires_approved_relevant_references(self):
        profile = IndustryProfile(name="Education", slug="education", review_status="pending_review",
                    profile_data={"scope": "Education navigation", "industry_category": "education",
                    "decision_patterns": [{"decision_category": "accessibility", "topic_terms": "keyboard navigation",
                    "recommendation": "Support keyboard navigation", "rationale": "Supports access",
                    "evidence_item_ids": [self.knowledge.id]}]})
        with self.assertRaises(ReviewError):
            validate_evidence(self.db, "industry", profile)
        apply_review(self.db, "knowledge", self.knowledge, approval(), "reviewer")
        profile.profile_data["decision_patterns"][0]["topic_terms"] = "photographic imagery"
        with self.assertRaises(ReviewError):
            validate_evidence(self.db, "industry", profile)
