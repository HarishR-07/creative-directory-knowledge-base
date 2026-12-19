import unittest
from unittest.mock import patch

from sqlalchemy import select

from app.models import DesignIntelligenceRecord
from app.review_service import apply_review, ReviewError
from app.schemas import ReviewDecision
from app.visual_intelligence.catalogue import approved_snapshot, create_proposal
from app.visual_intelligence.contracts import Domain, DomainDecision, VisualRequest, parse_payload
from app.visual_intelligence.service import recommend
from visual_fixtures import database, principle, approve


class VisualFoundationTests(unittest.TestCase):
    def setUp(self):
        self.engine, self.db, self.source = database()
        self.request = VisualRequest(context={"purpose": "editorial", "business_category": "education"})

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_registry_and_versions(self):
        for domain in Domain:
            self.assertEqual(parse_payload(principle(domain.value)).domain, domain)
        for update in ({"domain": "unknown"}, {"schema_version": "visual_knowledge.v9"},
                       {"kind": "unknown"}, {"extra": True}):
            with self.assertRaises(ValueError):
                parse_payload({**principle(), **update})

    def test_evidence_validation(self):
        data = principle()
        data["provenance"]["claims"][0] = {"path": "missing", "basis": "verified_fact"}
        with self.assertRaises(ValueError):
            parse_payload(data)
        data = principle()
        data["rights"] = {"state": "verified_permitted"}
        with self.assertRaises(ValueError):
            parse_payload(data)
        with self.assertRaises(ValueError):
            create_proposal(self.db, principle(), "missing", "author")

    def test_approved_attestation_and_determinism(self):
        pending = create_proposal(self.db, principle(name="Pending"), self.source.id, "author")
        row = approve(self.db, self.source, principle(name="Approved"))
        result = recommend(self.db, Domain.COLOUR, self.request)
        self.assertEqual(result.selected.record_id, row.id)
        self.assertNotIn(pending.id, result.model_dump_json())
        self.assertEqual(result.model_dump_json(), recommend(self.db, Domain.COLOUR, self.request).model_dump_json())
        pending.review_status = "approved"
        self.db.commit()
        self.assertNotIn(pending.id, approved_snapshot(self.db, [Domain.COLOUR]))

    def test_empty_context_and_response_validation(self):
        self.assertEqual(recommend(self.db, Domain.COLOUR, self.request).status, "insufficient_approved_knowledge")
        self.assertEqual(recommend(self.db, Domain.COLOUR, VisualRequest(context={})).status, "insufficient_request_context")
        with self.assertRaises(ValueError):
            DomainDecision(domain="colour", status="recommended", reasons=["Invalid"])

    def test_review_gate_and_rollback(self):
        row = create_proposal(self.db, principle(), self.source.id, "author")
        with self.assertRaises(ReviewError):
            apply_review(self.db, "design", row, ReviewDecision(status="approved", note="No checks"), "reviewer")
        decision = ReviewDecision(status="approved", note="Synthetic review", source_inspected=True,
            claim_supported=True, classification_appropriate=True, limitations_accurate=True)
        with patch.object(self.db, "commit", side_effect=RuntimeError("fixture failure")):
            with self.assertRaises(RuntimeError):
                apply_review(self.db, "design", row, decision, "reviewer")
        self.assertEqual(self.db.get(DesignIntelligenceRecord, row.id).review_status, "pending_review")

    def test_compatibility_and_gates(self):
        from app.typography_intelligence.contracts import RecommendationRequest
        self.assertEqual(RecommendationRequest().schema_version, "typography_request.v1")
        data = principle()
        data["constraints"] = {"capabilities": ["dark-theme"]}
        approve(self.db, self.source, data)
        self.assertEqual(recommend(self.db, Domain.COLOUR, self.request).status, "capability_limited")
        request = self.request.model_copy(update={"required_permissions": ["commercial"]})
        self.assertEqual(recommend(self.db, Domain.COLOUR, request).status, "policy_restricted")

    def test_api_authentication(self):
        from fastapi.testclient import TestClient
        from app.main import app
        client = TestClient(app)
        self.assertEqual(client.get("/api/v1/visual/domains").status_code, 401)
        self.assertEqual(client.post("/api/v1/visual/domains/colour/recommend", json={}).status_code, 401)
