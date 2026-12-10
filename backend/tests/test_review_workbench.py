import unittest

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db import Base
from app.main import get_knowledge, list_knowledge, review_knowledge
from app.models import AuditLog, KnowledgeChunk, KnowledgeEmbedding, KnowledgeFacet, KnowledgeItem, ReviewHistory, Source
from app.retrieval.service import search_knowledge
from app.schemas import ReviewDecision


class ReviewWorkbenchTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        self.source = Source(name="Guide", url="https://example.org/guide")
        self.db.add(self.source)
        self.db.flush()
        self.item = KnowledgeItem(title="Accessible navigation", normalized_title="accessible navigation", category="ux", summary="Use clear labels and predictable navigation.", details="Additional guidance", source_id=self.source.id, source_locator="Section 2", evidence_classification="design_pattern", review_status="pending_review")
        self.item.facets.append(KnowledgeFacet(facet_type="industry", value="Healthcare", normalized_value="healthcare"))
        self.db.add(self.item)
        for index in range(30):
            self.db.add(KnowledgeItem(title=f"Queue record {index}", normalized_title=f"queue record {index}", category="ux", summary="A searchable note", review_status="pending_review"))
        self.db.commit()

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_queue_search_filters_and_pages(self):
        result = list_knowledge(self.db, "admin", category="ux", q="predictable", industry="healthcare", source_id=self.source.id, page=1, page_size=10)
        self.assertEqual(result["total"], 1)
        self.assertEqual(result["items"][0].id, self.item.id)
        page = list_knowledge(self.db, "admin", page=2, page_size=10)
        self.assertEqual(page["page"], 2)
        self.assertEqual(len(page["items"]), 10)

    def test_detail_includes_source_facets_and_review_history(self):
        self.db.add(ReviewHistory(knowledge_item_id=self.item.id, previous_status="draft", new_status="pending_review", actor="reviewer", note="Submitted for review"))
        self.db.commit()
        details = get_knowledge(self.item.id, self.db, "admin")
        self.assertEqual(str(details["source"].url), self.source.url)
        self.assertEqual(details["facets"][0]["value"], "Healthcare")
        self.assertEqual(details["reviews"][0]["actor"], "reviewer")

    def test_review_decisions_audit_and_retrieval_gates(self):
        approved = ReviewDecision(status="approved", note="Checked against the cited guidance", source_inspected=True, claim_supported=True, classification_appropriate=True, limitations_accurate=True)
        review_knowledge(self.item.id, approved, self.db, "admin")
        chunk = KnowledgeChunk(knowledge_item_id=self.item.id, chunk_index=0, content="Navigation", content_hash="a" * 64)
        self.db.add(chunk)
        self.db.commit()
        self.assertEqual(len(search_knowledge(self.db, "navigation")[0]), 1)
        review_knowledge(self.item.id, ReviewDecision(status="archived", note="Approval revoked after review"), self.db, "admin")
        self.db.refresh(self.item)
        self.assertEqual(self.item.review_status, "archived")
        self.assertEqual(self.item.chunks, [])
        self.assertEqual(search_knowledge(self.db, "navigation")[0], [])
        audit = self.db.scalar(select(AuditLog).where(AuditLog.entity_id == self.item.id).order_by(AuditLog.created_at.desc()))
        self.assertEqual(audit.details["new_status"], "archived")

    def test_research_rejection_and_invalid_transitions(self):
        for status in ("research_required", "rejected"):
            review_knowledge(self.item.id, ReviewDecision(status=status, note="Needs a second independent source"), self.db, "admin")
            self.assertEqual(search_knowledge(self.db, "navigation")[0], [])
            with self.assertRaises(HTTPException) as error:
                review_knowledge(self.item.id, ReviewDecision(status="approved", note="Attempt approval", source_inspected=True, claim_supported=True, classification_appropriate=True, limitations_accurate=True), self.db, "admin")
            self.assertEqual(error.exception.status_code, 409)
            self.item.review_status = "pending_review"
            self.db.commit()

    def test_missing_rationale_is_rejected_by_schema(self):
        with self.assertRaises(HTTPException):
            review_knowledge(self.item.id, ReviewDecision(status="rejected", note=""), self.db, "admin")
        with self.assertRaises(ValidationError):
            ReviewDecision(status="rejected", note="x" * 4001)


if __name__ == "__main__":
    unittest.main()
