import json
from pathlib import Path
import unittest

from app.visual_intelligence.contracts import Domain, parse_payload
from app.visual_intelligence.catalogue import create_proposal, retrieve
from app.models import Source
from visual_fixtures import database


class ProposalTests(unittest.TestCase):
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
