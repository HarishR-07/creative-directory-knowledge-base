import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.auth import issue_access_token
from app.core.config import settings
from app.db import Base, get_db
from app.main import app
from app.models import AuditLog, DesignIntelligenceRecord, IndustryProfile, KnowledgeItem, ReviewHistory, Source, Technology


class UnifiedReviewAPITests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        source = Source(name="Documentation", url="https://example.org/docs")
        self.db.add(source)
        self.db.flush()
        self.knowledge = KnowledgeItem(title="Keyboard navigation", normalized_title="keyboard navigation",
            category="accessibility", summary="Keyboard navigation supports access", evidence_classification="design_pattern",
            source_locator="Section 1", source_id=source.id, review_status="pending_review")
        self.design = DesignIntelligenceRecord(domain="accessibility", title="Keyboard access",
            normalized_title="keyboard access", source_id=source.id, review_status="pending_review",
            record_data={"summary": "Keyboard access", "evidence_type": "design_pattern", "limitations": "Test with users",
                         "source_urls": [source.url], "source_locator": "Section 1"})
        self.tech = Technology(name="Example", category="framework", source_id=source.id,
            official_documentation_url=source.url, review_status="pending_research",
            research_data={"summary": "Example API", "tradeoffs": "Assess size", "evidence_type": "official_documentation_summary",
                           "source_urls": [source.url], "source_locator": "API overview"})
        self.db.add_all([self.knowledge, self.design, self.tech])
        self.db.flush()
        self.industry = IndustryProfile(name="Education", slug="education", review_status="pending_review",
            profile_data={"scope": "Education navigation", "industry_category": "education", "decision_patterns": [
                {"decision_category": "accessibility", "topic_terms": "keyboard navigation",
                 "recommendation": "Support keyboard navigation", "rationale": "Supports access",
                 "evidence_item_ids": [self.knowledge.id]}]})
        self.db.add(self.industry)
        self.db.commit()
        self.ids = {kind: obj.id for kind, obj in [("knowledge", self.knowledge), ("design", self.design),
                                                   ("technology", self.tech), ("industry", self.industry)]}
        def override_db():
            with Session(self.engine) as session:
                yield session
        app.dependency_overrides[get_db] = override_db
        self.config = patch.multiple(settings, app_secret_key="test-secret-" * 5, admin_username="reviewer",
                                     admin_password_hash="test-hash")
        self.config.start()
        self.client = TestClient(app)
        self.headers = {"Authorization": "Bearer " + issue_access_token("reviewer")}
        self.approval = {"status": "approved", "note": "Verified source and limitations",
                         "source_inspected": True, "claim_supported": True,
                         "classification_appropriate": True, "limitations_accurate": True}

    def tearDown(self):
        self.client.close()
        app.dependency_overrides.pop(get_db, None)
        self.config.stop()
        self.db.close()
        self.engine.dispose()

    def test_queue_authorization_and_four_approvals(self):
        self.assertEqual(self.client.get("/api/v1/reviews").status_code, 401)
        queue = self.client.get("/api/v1/reviews", headers=self.headers).json()
        self.assertEqual(queue["total"], 4)
        for kind, record_id in self.ids.items():
            with self.subTest(kind=kind):
                path = f"/api/v1/reviews/{kind}/{record_id}"
                self.assertEqual(self.client.post(path + "/decision", json=self.approval).status_code, 401)
                detail = self.client.get(path, headers=self.headers)
                self.assertEqual(detail.status_code, 200)
                self.assertIn("evidence", detail.json())
                self.assertEqual(self.client.post(path + "/decision", headers=self.headers, json=self.approval).status_code, 200)
                history = self.client.get(path + "/history", headers=self.headers).json()["items"]
                self.assertEqual(len(history), 1)
                self.assertEqual(history[0]["actor"], "reviewer")
                self.assertEqual(history[0]["new_status"], "approved")
                self.assertEqual(self.client.post(path + "/decision", headers=self.headers, json=self.approval).status_code, 409)
        self.assertEqual(len(self.db.scalars(select(AuditLog)).all()), 4)
        self.assertEqual(len(self.db.scalars(select(ReviewHistory)).all()), 1)

    def test_research_rejection_archival_and_invalid_evidence(self):
        for kind, record_id in self.ids.items():
            with self.subTest(kind=kind):
                path = f"/api/v1/reviews/{kind}/{record_id}/decision"
                self.assertEqual(self.client.post(path, headers=self.headers, json={"status": "approved", "note": "Missing checks"}).status_code, 422)
                for status in ("research_required", "rejected", "archived"):
                    response = self.client.post(path, headers=self.headers, json={"status": status, "note": "Needs additional research"})
                    self.assertEqual(response.status_code, 200, response.text)

    def test_legacy_history_and_motion_events(self):
        self.db.add(ReviewHistory(knowledge_item_id=self.knowledge.id, previous_status="draft",
                                  new_status="pending_review", actor="legacy", note="Submitted for review"))
        self.db.add(AuditLog(actor="legacy", action="motion_pattern.reviewed", entity_type="design_intelligence_record",
                             entity_id=self.design.id, details={"previous_status": "pending_review", "new_status": "rejected", "note": "Legacy review"}))
        self.db.commit()
        for kind in ("knowledge", "design"):
            response = self.client.get(f"/api/v1/reviews/{kind}/{self.ids[kind]}/history", headers=self.headers)
            self.assertEqual(response.json()["items"][0]["actor"], "legacy")

    def test_evidence_edits_are_authorized_audited_and_blocked_after_approval(self):
        path = f"/api/v1/reviews/knowledge/{self.ids['knowledge']}"
        edit = {"source_locator": "Section 2", "note": "Corrected source locator"}
        self.assertEqual(self.client.patch(path + "/evidence", json=edit).status_code, 401)
        self.assertEqual(self.client.patch(path + "/evidence", headers=self.headers, json=edit).status_code, 200)
        self.assertEqual(self.client.get(path, headers=self.headers).json()["evidence"]["source_locator"], "Section 2")
        self.assertEqual(self.client.post(path + "/decision", headers=self.headers, json=self.approval).status_code, 200)
        self.assertEqual(self.client.patch(path + "/evidence", headers=self.headers, json=edit).status_code, 409)
        events = self.db.scalars(select(AuditLog).where(AuditLog.action == "knowledge_item.evidence_updated")).all()
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].actor, "reviewer")

    def test_structured_evidence_edit_rejects_invalid_fields_and_source(self):
        path = f"/api/v1/reviews/design/{self.ids['design']}/evidence"
        for edit in ({"source_id": "missing"}, {"official_documentation_url": "https://example.org"}):
            response = self.client.patch(path, headers=self.headers, json={**edit, "note": "Correct provenance"})
            self.assertEqual(response.status_code, 422)
        self.assertEqual(self.db.scalars(select(AuditLog)).all(), [])
