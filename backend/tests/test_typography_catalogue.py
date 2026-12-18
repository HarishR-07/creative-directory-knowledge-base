import copy
import json
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db import Base
from app.models import AuditLog, DesignIntelligenceRecord, Source
from app.review_service import ReviewError, apply_review
from app.review_api import EvidenceUpdate, update_evidence
from app.schemas import ReviewDecision
from app.typography_catalogue import (
    TypographyError, create_typography_record, validate_record, validate_typography_record,
)
from app.typography_schemas import TYPOGRAPHY_ADAPTER, record_data_projection

EXAMPLES = Path(__file__).resolve().parents[2] / "docs/milestones/M17_STAGE_B_EXAMPLES.json"


class TypographyCatalogueTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        self.source = Source(name="Synthetic source", url="https://example.org/typography")
        self.db.add(self.source)
        self.db.commit()
        self.examples = json.loads(EXAMPLES.read_text(encoding="utf-8"))
        self.approval = ReviewDecision(status="approved", note="Inspected example evidence",
            source_inspected=True, claim_supported=True, classification_appropriate=True, limitations_accurate=True)

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def example(self, kind):
        row = copy.deepcopy(next(row for row in self.examples if row["kind"] == kind))
        row["provenance"]["basis"] = "editorial_judgment"
        row["provenance"]["claims"][0]["basis"] = "editorial_judgment"
        if kind == "font_family":
            row["provenance"]["claims"].append({"field_path": "assets.0", "basis": "official_documentation",
                                                  "source_keys": ["example"]})
        return row

    def create(self, title, payload):
        return create_typography_record(self.db, title=title, payload=payload,
                                        source_id=self.source.id, actor="researcher")

    def classification(self):
        row = self.create("Example serif", self.example("classification"))
        apply_review(self.db, "design", row, self.approval, "reviewer")
        return row

    def family(self, name="Example Family"):
        payload = self.example("font_family")
        payload["canonical_name"] = name
        return self.create(name, payload)

    def test_pending_creation_duplicates_and_source_identity(self):
        self.classification()
        family = self.family()
        self.assertEqual(family.review_status, "pending_review")
        duplicate = self.example("font_family")
        duplicate["canonical_name"] = "Ｅxample   Family"
        with self.assertRaises(TypographyError):
            self.create("Ｅxample   Family", duplicate)
        alias = self.example("font_family")
        alias["canonical_name"] = "Another Family"
        alias["aliases"] = ["example family"]
        with self.assertRaises(TypographyError):
            self.create("Another Family", alias)
        other = Source(name="Other", url="https://example.org/other")
        self.db.add(other)
        self.db.commit()
        with self.assertRaises(TypographyError):
            validate_typography_record(self.db, domain=family.domain, title=family.title, data=family.record_data,
                                       source_id=other.id, record_id=family.id)
        self.assertEqual(len(self.db.scalars(select(DesignIntelligenceRecord)).all()), 2)

    def test_pair_references_approval_and_archival(self):
        self.classification()
        first, second = self.family(), self.family("Second Family")
        pairing = self.example("pairing")
        pairing["primary"]["family_id"] = first.id
        pairing["secondary"]["family_id"] = second.id
        row = self.create("Example pairing", pairing)
        with self.assertRaises(ReviewError):
            apply_review(self.db, "design", row, self.approval, "reviewer")
        apply_review(self.db, "design", first, self.approval, "reviewer")
        apply_review(self.db, "design", second, self.approval, "reviewer")
        apply_review(self.db, "design", row, self.approval, "reviewer")
        with self.assertRaises(ReviewError):
            apply_review(self.db, "design", first, ReviewDecision(status="archived", note="Retire this family"), "reviewer")
        apply_review(self.db, "design", row, ReviewDecision(status="archived", note="Retire this pairing"), "reviewer")
        apply_review(self.db, "design", first, ReviewDecision(status="archived", note="Retire this family"), "reviewer")

    def test_invalid_references_and_role_weights(self):
        with self.assertRaises(TypographyError):
            self.family()
        self.classification()
        family = self.family()
        role = self.example("role")
        role["style"]["family_id"] = family.id
        role["style"]["weight"] = 900
        with self.assertRaises(TypographyError):
            self.create("Body role", role)
        role["style"]["weight"] = 500
        self.create("Body role", role)
        role["style"]["family_id"] = "00000000-0000-4000-8000-000000000099"
        with self.assertRaises(TypographyError):
            self.create("Missing family role", role)

    def test_classification_cycles_and_immutable_codes(self):
        parent = self.classification()
        child = self.example("classification")
        child.update(code="example-slab", parent_code="example-serif", label="Example slab")
        self.create("Example slab", child)
        changed = self.example("classification")
        changed["parent_code"] = "example-slab"
        projection = record_data_projection(TYPOGRAPHY_ADAPTER.validate_json(json.dumps(changed)))
        with self.assertRaises(TypographyError):
            validate_record(self.db, parent, data=projection)
        changed["code"] = "changed-code"
        projection = record_data_projection(TYPOGRAPHY_ADAPTER.validate_json(json.dumps(changed)))
        with self.assertRaises(TypographyError):
            validate_record(self.db, parent, data=projection)

    def test_creation_rollback_and_draft_approval_gate(self):
        with patch.object(self.db, "commit", side_effect=RuntimeError("commit failed")):
            with self.assertRaises(RuntimeError):
                self.create("Example serif", self.example("classification"))
        self.assertEqual(self.db.scalars(select(DesignIntelligenceRecord)).all(), [])
        self.assertEqual(self.db.scalars(select(AuditLog)).all(), [])
        draft = self.example("classification")
        draft["provenance"]["basis"] = "ai_draft"
        row = self.create("Example serif", draft)
        with self.assertRaises(ReviewError):
            apply_review(self.db, "design", row, self.approval, "reviewer")
        self.assertEqual(row.review_status, "pending_review")

    def test_approval_requires_matching_claim_sources(self):
        self.classification()
        payload = self.example("font_family")
        payload["provenance"]["claims"] = payload["provenance"]["claims"][:1]
        family = self.create("Example Family", payload)
        with self.assertRaises(ReviewError):
            apply_review(self.db, "design", family, self.approval, "reviewer")
        self.assertEqual(family.review_status, "pending_review")

    def test_duplicate_pair_and_wrong_reference_type(self):
        classification = self.classification()
        first, second = self.family(), self.family("Second Family")
        pairing = self.example("pairing")
        pairing["primary"]["family_id"] = first.id
        pairing["secondary"]["family_id"] = classification.id
        with self.assertRaises(TypographyError):
            self.create("Wrong reference", pairing)
        pairing["secondary"]["family_id"] = second.id
        self.create("First pairing", pairing)
        with self.assertRaises(TypographyError):
            self.create("Duplicate pairing", pairing)

    def test_legacy_evidence_editor_cannot_bypass_typed_validation(self):
        self.classification()
        family = self.family()
        original = copy.deepcopy(family.record_data)
        invalid = {**original, "schema_version": "typography.v2"}
        with self.assertRaises(HTTPException) as error:
            update_evidence("design", family.id, EvidenceUpdate(note="Correct evidence", evidence=invalid),
                            self.db, "reviewer")
        self.assertEqual(error.exception.status_code, 422)
        self.assertEqual(family.record_data, original)
        with self.assertRaises(HTTPException):
            update_evidence("design", family.id, EvidenceUpdate(note="Remove source", source_id=None),
                            self.db, "reviewer")
