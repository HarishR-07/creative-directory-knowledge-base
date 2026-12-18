"""Isolated approved-catalogue tests. All approvals use the M16 review service."""
import copy
import json
from pathlib import Path
import unittest
from uuid import uuid4

from sqlalchemy import create_engine, event, select, update
from sqlalchemy.orm import Session

from app.db import Base
from app.models import AuditLog, DesignIntelligenceRecord, Source
from app.review_service import apply_review
from app.schemas import ReviewDecision
from app.typography_catalogue import create_typography_record
from app.typography_intelligence.catalogue import CatalogueQuery, CatalogueResult, retrieve_catalogue

EXAMPLES = Path(__file__).resolve().parents[2] / "docs/milestones/M17_STAGE_B_EXAMPLES.json"


class ApprovedCatalogueTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        self.source = Source(name="Synthetic", url="https://example.org/typography")
        self.db.add(self.source)
        self.db.commit()
        self.examples = json.loads(EXAMPLES.read_text(encoding="utf-8"))
        self.approval = ReviewDecision(status="approved", note="Inspected synthetic evidence",
            source_inspected=True, claim_supported=True, classification_appropriate=True,
            limitations_accurate=True)

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def payload(self, kind):
        data = copy.deepcopy(next(p for p in self.examples if p["kind"] == kind))
        data["provenance"]["basis"] = "editorial_judgment"
        data["provenance"]["claims"][0]["basis"] = "editorial_judgment"
        if kind == "font_family":
            data["provenance"]["claims"].append({"field_path": "assets.0", "basis": "official_documentation",
                                                  "source_keys": ["example"]})
        if kind in {"role", "system"}:
            data["provenance"]["claims"].append({"field_path": "style" if kind == "role" else "roles",
                                                  "basis": "editorial_judgment", "source_keys": ["example"]})
        return data

    def create(self, title, data, approve=True):
        row = create_typography_record(self.db, title=title, payload=data, source_id=self.source.id,
                                       actor="researcher")
        if approve:
            apply_review(self.db, "design", row, self.approval, "reviewer")
        return row

    def family(self, name="Example Family", approve=True, mutate=None):
        data = self.payload("font_family")
        data["canonical_name"] = name
        if mutate:
            mutate(data)
        return self.create(name, data, approve)

    def setup_family(self):
        self.create("Example serif", self.payload("classification"))
        return self.family()

    def read(self, **kwargs):
        return retrieve_catalogue(self.db, CatalogueQuery(**kwargs))

    def test_empty_and_pending(self):
        self.create("Example serif", self.payload("classification"), False)
        result = self.read()
        self.assertEqual(result.status, "insufficient_approved_knowledge")
        self.assertEqual(result.insufficient.status, "insufficient_approved_knowledge")
        self.assertTrue(result.insufficient.reason_codes)
        self.assertEqual(result.items, [])
        self.assertEqual(CatalogueResult.model_validate_json(result.model_dump_json()), result)

    def test_review_states_and_missing_audit_fail_closed(self):
        row = self.create("Example serif", self.payload("classification"), False)
        for status in ("pending_review", "rejected", "archived", "research_required", "pending_research"):
            self.db.execute(update(DesignIntelligenceRecord).where(DesignIntelligenceRecord.id == row.id)
                            .values(review_status=status))
            self.db.commit()
            self.assertEqual(self.read().items, [])
        self.db.execute(update(DesignIntelligenceRecord).where(DesignIntelligenceRecord.id == row.id)
                        .values(review_status="approved"))
        self.db.commit()
        self.assertEqual(self.read().items, [])

    def test_missing_status_not_approved(self):
        row = self.create("Example serif", self.payload("classification"), False)
        # SQLite NOT NULL prevents missing status; an empty value is equally non-authoritative.
        self.db.execute(update(DesignIntelligenceRecord).where(DesignIntelligenceRecord.id == row.id)
                        .values(review_status=""))
        self.db.commit()
        self.assertEqual(self.read().items, [])

    def test_incomplete_attestation_and_latest_archive(self):
        row = self.create("Example serif", self.payload("classification"))
        audit = self.db.scalar(select(AuditLog).where(AuditLog.entity_id == row.id,
            AuditLog.action == "design_intelligence_record.reviewed"))
        audit.details = {**audit.details, "confirmations": {"source_inspected": True}}
        self.db.commit()
        self.assertEqual(self.read().items, [])
        audit.details = {**audit.details, "confirmations": self.approval.model_dump(exclude={"status", "note"})}
        self.db.commit()
        apply_review(self.db, "design", row, ReviewDecision(status="archived", note="Retire example"), "reviewer")
        self.assertEqual(self.read().items, [])

    def test_all_domains_and_references(self):
        first = self.setup_family()
        second = self.family("Second Family")
        pair = self.payload("pairing")
        pair["primary"]["family_id"], pair["secondary"]["family_id"] = first.id, second.id
        self.create("Example pairing", pair)
        role = self.payload("role")
        role["style"]["family_id"] = first.id
        self.create("Example body", role)
        system = self.payload("system")
        system["roles"][0]["family_id"] = first.id
        self.create("Example system", system)
        result = self.read()
        self.assertEqual(result.total, 6)
        self.assertEqual({i.record.reference.kind for i in result.items},
                         {"font_family", "classification", "pairing", "role", "system"})
        pair_item = self.read(kinds=["pairing"], pairing_family_id=first.id, role="body").items
        self.assertEqual(len(pair_item), 1)
        self.assertEqual({r.reference.record_id for r in pair_item[0].related_families}, {first.id, second.id})
        self.assertEqual(self.read(kinds=["role"], role="body").total, 1)
        self.assertEqual(self.read(kinds=["system"], role="hero", scale="fluid").total, 1)

    def test_invalid_payload_and_ineligible_dependency(self):
        first = self.setup_family()
        second = self.family("Second Family")
        pair = self.payload("pairing")
        pair["primary"]["family_id"], pair["secondary"]["family_id"] = first.id, second.id
        self.create("Example pairing", pair)
        self.db.execute(update(DesignIntelligenceRecord).where(DesignIntelligenceRecord.id == second.id)
                        .values(review_status="research_required"))
        self.db.commit()
        self.assertEqual(self.read(kinds=["pairing"]).items, [])
        self.db.execute(update(DesignIntelligenceRecord).where(DesignIntelligenceRecord.id == first.id)
                        .values(record_data={"kind": "font_family"}))
        self.db.commit()
        self.assertEqual(self.read(kinds=["font_family"]).items, [])

    def test_classification_and_usage(self):
        family = self.setup_family()
        self.assertEqual(self.read(kinds=["font_family"], classification="example-serif").total, 1)
        self.assertEqual(self.read(kinds=["classification"], classification="example-serif", classification_axis="form").total, 1)
        usage = family.record_data["intended_usage"][0]
        self.assertEqual(self.read(kinds=["font_family"], usage=usage, family_name="EXAMPLE").total, 1)
        self.assertEqual(self.read(kinds=["font_family"], usage="not-present").status, "no_matches")

    def test_asset_specific_filters_and_unknown(self):
        self.create("Example serif", self.payload("classification"))
        def mutate(data):
            asset = data["assets"][0]
            asset["coverage"] = [{"script": "Latn", "coverage": "documented", "languages": ["en"], "source_keys": ["example"]}]
            other = copy.deepcopy(asset)
            other.update(key="example-italic", kind="static", weights=[700], styles=["italic"], axes=[],
                         optical_sizing=False, coverage=[{"script": "Cyrl", "coverage": "partial", "source_keys": ["example"]}])
            data["assets"].append(other)
            data["provenance"]["claims"].append({"field_path": "assets.1", "basis": "official_documentation",
                                                 "source_keys": ["example"]})
        self.family(mutate=mutate)
        result = self.read(kinds=["font_family"], script="Latn", language="en", font_kind="variable",
                           weight=550, axis="wght", format="woff2", availability="documented_reference")
        self.assertEqual(result.total, 1)
        self.assertEqual([a.key for a in result.items[0].matching_assets], ["example-variable"])
        self.assertEqual(self.read(kinds=["font_family"], script="Latn", style="italic").total, 0)
        self.assertEqual(self.read(kinds=["font_family"], script="Cyrl").unknown_count, 1)
        self.assertEqual(self.read(kinds=["font_family"], optical_sizing=True).status, "no_matches")
        self.assertEqual(self.read(kinds=["font_family"], permission="website",
                                   permission_state="verified_permitted").unknown_count, 1)
        unknown = self.read(kinds=["font_family"], permission="website", permission_state="unknown")
        self.assertEqual(unknown.total, 1)

    def test_provenance_and_serialization(self):
        self.setup_family()
        result = self.read(kinds=["font_family"])
        record = result.items[0].record
        self.assertEqual(record.review.reviewer, "reviewer")
        self.assertTrue(record.payload.provenance.limitations)
        self.assertTrue(record.evidence)
        self.assertTrue(any(e.classification == "contextual_judgment" for e in record.evidence))
        self.assertEqual(record.payload.assets[0].licensing.website.state, "unknown")
        self.assertEqual(CatalogueResult.model_validate_json(result.model_dump_json()), result)

    def test_verified_asset_license_is_scoped_and_conditions_remain_unconfirmed(self):
        self.create("Example serif", self.payload("classification"))
        def mutate(data):
            data["provenance"]["sources"].append({"key": "license", "url": "https://example.org/license",
                "locator": "Synthetic license terms", "source_kind": "official_license", "checked_on": "2026-01-01"})
            data["assets"][0]["licensing"] = {"name": "Synthetic terms", "license_url": "https://example.org/license",
                "website": {"state": "verified_permitted", "source_keys": ["license"],
                            "restrictions": ["Retain notices"]},
                "redistribution": {"state": "verified_restricted", "source_keys": ["license"],
                                   "restrictions": ["No redistribution"]},
                "attribution": {"state": "required", "source_keys": ["license"], "instructions": ["Credit author"]}}
        self.family(mutate=mutate)
        result = self.read(kinds=["font_family"], permission="website", permission_state="verified_permitted")
        self.assertEqual(result.total, 1)
        item = result.items[0]
        license = item.asset_licenses[0]
        checks = {p.dimension.value: p for p in license.permissions}
        self.assertEqual(checks["redistribution"].state, "verified_restricted")
        self.assertEqual(checks["commercial_website"].state, "unknown")
        self.assertFalse(checks["website"].conditions_satisfied)
        self.assertFalse(license.attribution.fulfilled)
        evidence = {e.id: e for e in item.record.evidence}
        self.assertEqual(evidence[checks["website"].evidence_ids[0]].asset_key, license.asset_key)
        self.assertEqual(self.read(kinds=["font_family"], permission="commercial_website",
                                   permission_state="verified_permitted").unknown_count, 1)

    def test_classification_ancestors_and_characteristics(self):
        self.create("Example serif", self.payload("classification"))
        child = self.payload("classification")
        child.update(code="example-slab", label="Example slab", parent_code="example-serif")
        self.create("Example slab", child)
        def mutate(data):
            data["classifications"] = ["example-slab"]
            data["characteristics"] = [{"dimension": "contrast", "value": "High",
                "basis": "editorial_judgment"}, {"dimension": "density", "value": "Compact", "basis": "hypothesis"}]
        self.family(mutate=mutate)
        self.assertEqual(self.read(kinds=["font_family"], classification="example-serif",
                                   characteristic_dimension="contrast", characteristic_value="high").total, 1)
        self.assertEqual(self.read(kinds=["font_family"], characteristic_dimension="density").unknown_count, 1)

    def test_stable_pagination_and_no_duplicates(self):
        self.setup_family()
        self.family("Zebra Family")
        self.family("Alpha Family")
        query = dict(kinds=["font_family"], page_size=1)
        pages = [self.read(**query, page=n) for n in (1, 2, 3, 4)]
        self.assertEqual([p.items[0].record.title for p in pages[:3]],
                         ["Alpha Family", "Example Family", "Zebra Family"])
        self.assertFalse(pages[3].items)
        self.assertEqual(len({p.fingerprint for p in pages}), 1)
        self.assertEqual(len({p.items[0].record.reference.record_id for p in pages[:3]}), 3)

    def test_query_validation(self):
        for data in ({"page": 0}, {"page_size": 101}, {"script": "latin"}, {"kinds": ["role", "role"]},
                     {"permission": "website"}, {"characteristic_value": "friendly"}, {"weight": True},
                     {"include_pending": True}):
            with self.subTest(data=data), self.assertRaises(ValueError):
                CatalogueQuery(**data)

    def test_read_only_bounded_queries(self):
        self.setup_family()
        statements = []
        def capture(conn, cursor, statement, parameters, context, many):
            statements.append(statement)
        event.listen(self.engine, "before_cursor_execute", capture)
        try:
            self.read()
        finally:
            event.remove(self.engine, "before_cursor_execute", capture)
        self.assertEqual(len(statements), 1)
        self.assertTrue(all(s.lstrip().upper().startswith("SELECT") for s in statements))

    def test_no_writes_or_autoflush(self):
        self.setup_family()
        pending = Source(id=str(uuid4()), name="Uncommitted", url="https://example.org/pending")
        self.db.add(pending)
        self.read()
        self.assertIn(pending, self.db.new)
        self.db.rollback()


if __name__ == "__main__":
    unittest.main()
