import unittest

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db import Base
from app.main import create_knowledge, create_source, export_approved_csv, import_json
from app.models import AuditLog, KnowledgeItem
from app.schemas import KnowledgeCreate, KnowledgeImportRequest, SourceCreate


class AdminAuditTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)

    def tearDown(self) -> None:
        self.db.close()
        self.engine.dispose()

    def test_source_and_knowledge_creation_are_audited(self) -> None:
        source = create_source(SourceCreate(name="Authority", url="https://example.org"), self.db, "admin")
        item = create_knowledge(
            KnowledgeCreate(title="Reviewable principle", category="ux", summary="A sourced note."),
            self.db,
            "admin",
        )
        actions = set(self.db.scalars(select(AuditLog.action)))
        self.assertEqual(item.review_status, "pending_review")
        self.assertIn("source.created", actions)
        self.assertIn("knowledge.created", actions)
        self.assertTrue(source.id)

    def test_import_and_export_are_audited(self) -> None:
        imported = import_json(
            KnowledgeImportRequest(items=[KnowledgeCreate(title="Import draft", category="ux", summary="Draft text.")]),
            self.db,
            "admin",
        )
        self.assertEqual(imported.imported, 1)
        item = self.db.scalar(select(KnowledgeItem).where(KnowledgeItem.title == "Import draft"))
        assert item is not None
        item.review_status = "approved"
        item.title = "=1+1"
        self.db.commit()

        response = export_approved_csv(self.db, "admin")
        self.assertIn("'=1+1", response.body.decode("utf-8"))
        actions = set(self.db.scalars(select(AuditLog.action)))
        self.assertIn("knowledge.imported.json", actions)
        self.assertIn("knowledge.exported.approved_csv", actions)


if __name__ == "__main__":
    unittest.main()
