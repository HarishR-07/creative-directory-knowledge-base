import json
from pathlib import Path
import unittest

from app.visual_intelligence.contracts import Domain, parse_payload
from app.visual_intelligence.catalogue import create_proposal, retrieve
from app.models import Source
from visual_fixtures import database


class ProposalTests(unittest.TestCase):
    def test_secondary_sector_research_is_scoped_and_unapproved(self):
        path = Path(__file__).resolve().parents[1] / "knowledge/m21/sector_research.json"
        records = [parse_payload(r) for r in json.loads(path.read_text(encoding="utf-8"))]
        self.assertEqual(len(records), 6)
        self.assertTrue(all(len(r.suitability.categories) == 1 and
                            r.provenance.claims[0].basis == "contextual_judgment" for r in records))

    def test_proposals_are_valid_and_scoped(self):
        path = Path(__file__).resolve().parents[1] / "knowledge/m21/creative_proposals.json"
        records = json.loads(path.read_text(encoding="utf-8"))
        parsed = [parse_payload(record) for record in records]
        self.assertEqual(len(parsed), 18)
        self.assertEqual({c for p in parsed for c in p.suitability.categories},
                         {"architecture", "saas", "hospitality"})
        self.assertTrue(all(p.provenance.claims[0].basis == "contextual_judgment" for p in parsed))
        self.assertTrue(all(p.rights.state == "unknown" for p in parsed))

    def test_staged_proposal_never_enters_approved_catalogue(self):
        path = Path(__file__).resolve().parents[1] / "knowledge/m21/creative_proposals.json"
        record = json.loads(path.read_text(encoding="utf-8"))[0]
        engine, db, _ = database()
        try:
            source = Source(name="M21 test source", url=record["provenance"]["sources"][0]["url"])
            db.add(source)
            db.commit()
            row = create_proposal(db, record, source.id, "test-reviewer")
            self.assertEqual(row.review_status, "pending_review")
            self.assertEqual(retrieve(db, [Domain(row.domain)]), [])
        finally:
            db.close()
            engine.dispose()

    def test_experience_proposals_use_typed_review_contracts(self):
        path = Path(__file__).resolve().parents[1] / "knowledge/m21/experience_proposals.json"
        records = [parse_payload(r) for r in json.loads(path.read_text(encoding="utf-8"))]
        self.assertEqual(len(records), 9)
        self.assertEqual({r.domain for r in records},
                         {Domain.MOTION, Domain.INTERACTION, Domain.SPATIAL_STORYTELLING})
        self.assertTrue(all(not r.eligibility_issues() for r in records))
        self.assertTrue(all(r.rights.state == "unknown" for r in records))
