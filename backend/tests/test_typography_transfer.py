import copy
import json
import unittest
from pathlib import Path

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.db import Base
from app.models import AuditLog, DesignIntelligenceRecord, Source
from app.review_service import apply_review
from app.schemas import ReviewDecision
from app.typography_catalogue import TypographyError
from app.typography_transfer import CatalogueTransfer, import_catalogue, export_catalogue

SEED = Path(__file__).resolve().parents[2] / "data/seeds/typography_catalogue.v1.json"


class TypographyTransferTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        self.seed = json.loads(SEED.read_text(encoding="utf-8"))

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_seed_import_is_pending_and_idempotent(self):
        document = CatalogueTransfer.model_validate(self.seed)
        result = import_catalogue(self.db, document, "researcher")
        self.assertEqual(len(result["created"]), 30)
        rows = self.db.scalars(select(DesignIntelligenceRecord)).all()
        self.assertEqual({r.review_status for r in rows}, {"pending_review"})
        again = import_catalogue(self.db, document, "researcher")
        self.assertEqual(len(again["unchanged"]), 30)
        self.assertEqual(self.db.scalar(select(func.count()).select_from(AuditLog)), 30)
        exported = export_catalogue(self.db)
        self.assertEqual(len(exported["records"]), 30)
        self.assertEqual(len(import_catalogue(self.db, CatalogueTransfer.model_validate(exported), "researcher")["unchanged"]), 30)

    def test_batch_rolls_back_sources_records_and_audit(self):
        bad = copy.deepcopy(self.seed)
        next(r for r in bad["records"] if r["payload"]["kind"] == "pairing")["payload"]["primary"]["family_id"] = "00000000-0000-4000-8000-000000000000"
        with self.assertRaises(TypographyError):
            import_catalogue(self.db, CatalogueTransfer.model_validate(bad), "researcher")
        for model in (Source, AuditLog, DesignIntelligenceRecord):
            self.assertEqual(self.db.scalar(select(func.count()).select_from(model)), 0)

    def test_conflict_preserves_existing_record(self):
        import_catalogue(self.db, CatalogueTransfer.model_validate(self.seed), "researcher")
        bad = copy.deepcopy(self.seed)
        bad["records"][0]["title"] = "Conflicting title"
        with self.assertRaises(TypographyError):
            import_catalogue(self.db, CatalogueTransfer.model_validate(bad), "researcher")
        self.assertEqual(self.db.get(DesignIntelligenceRecord, self.seed["records"][0]["id"]).title,
                         self.seed["records"][0]["title"])

    def test_researched_records_can_be_reviewed_in_dependency_order(self):
        import_catalogue(self.db, CatalogueTransfer.model_validate(self.seed), "researcher")
        decision = ReviewDecision(status="approved", note="Verified in isolated test only",
            source_inspected=True, claim_supported=True, classification_appropriate=True, limitations_accurate=True)
        order = {"classification": 0, "font_family": 1, "role": 2, "pairing": 3, "system": 4}
        for item in sorted(self.seed["records"], key=lambda r: order[r["payload"]["kind"]]):
            row = self.db.get(DesignIntelligenceRecord, item["id"])
            apply_review(self.db, "design", row, decision, "test-reviewer")
            self.assertEqual(row.review_status, "approved")
