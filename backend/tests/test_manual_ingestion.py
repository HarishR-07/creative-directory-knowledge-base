import unittest

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.db import Base
from app.ingestion.manual import ingest_manual_text
from app.models import AuditLog, IngestionJob, KnowledgeItem, Source, SourceVersion
from app.schemas import ManualIngestionCreate


class ManualIngestionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        self.source = Source(name="Test source", url="https://example.org/guide", source_type="documentation")
        self.db.add(self.source)
        self.db.commit()

    def tearDown(self) -> None:
        self.db.close()
        self.engine.dispose()

    def payload(self, **updates) -> ManualIngestionCreate:
        values = {
            "source_id": self.source.id,
            "title": "Accessible content",
            "category": "accessibility",
            "summary": "A sourced draft for human review.",
            "extracted_text": "Provide a text alternative for meaningful non-text content.",
        }
        values.update(updates)
        return ManualIngestionCreate(**values)

    def count(self, model) -> int:
        return self.db.scalar(select(func.count()).select_from(model)) or 0

    def test_creates_pending_draft_with_provenance_and_audit(self) -> None:
        job = ingest_manual_text(self.payload(), self.db, "admin", "request-1")
        self.assertEqual(job.result_data["outcome"], "pending_review")
        self.assertEqual(self.db.get(KnowledgeItem, job.result_data["knowledge_item_id"]).review_status, "pending_review")
        self.assertEqual(self.count(SourceVersion), 1)
        self.assertEqual(self.count(AuditLog), 2)

    def test_same_key_and_payload_returns_original_job(self) -> None:
        first = ingest_manual_text(self.payload(), self.db, "admin", "request-2")
        repeated = ingest_manual_text(self.payload(), self.db, "admin", "request-2")
        self.assertEqual(first.id, repeated.id)
        self.assertEqual(self.count(IngestionJob), 1)
        self.assertEqual(self.count(KnowledgeItem), 1)

    def test_reusing_key_for_different_payload_is_rejected(self) -> None:
        ingest_manual_text(self.payload(), self.db, "admin", "request-3")
        with self.assertRaisesRegex(ValueError, "different request"):
            ingest_manual_text(self.payload(summary="Different summary"), self.db, "admin", "request-3")

    def test_duplicate_content_and_possible_conflict_are_reported(self) -> None:
        ingest_manual_text(self.payload(), self.db, "admin")
        duplicate = ingest_manual_text(self.payload(title="Another title"), self.db, "admin")
        conflict = ingest_manual_text(
            self.payload(extracted_text="A different evidence passage with the same knowledge title."), self.db, "admin"
        )
        self.assertEqual(duplicate.result_data["outcome"], "duplicate_source_content")
        self.assertEqual(conflict.result_data["outcome"], "possible_conflict")
        self.assertEqual(self.count(KnowledgeItem), 1)

    def test_unknown_source_is_rejected(self) -> None:
        with self.assertRaisesRegex(LookupError, "Source not found"):
            ingest_manual_text(self.payload(source_id="missing"), self.db, "admin")


if __name__ == "__main__":
    unittest.main()
