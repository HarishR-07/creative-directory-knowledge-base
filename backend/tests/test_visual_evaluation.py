import json
import unittest

from app.visual_intelligence.direction import DirectionRequest, recommend_direction
from app.visual_intelligence.catalogue import create_proposal
from visual_fixtures import database, palette
from visual_benchmark import DATA, catalogue, evaluate, request_for, integrity_checks


class VisualEvaluationTests(unittest.TestCase):
    def test_independent_benchmark_reproducibility_and_dimensions(self):
        briefs = json.loads(DATA.read_text(encoding="utf-8"))["briefs"]
        reports = []
        for _ in range(2):
            engine, db = catalogue()
            try:
                reports.append(evaluate(db, briefs))
            finally:
                db.close()
                engine.dispose()
        self.assertEqual(reports[0], reports[1])
        report = reports[0]
        self.assertEqual(len(report["briefs"]), 8)
        self.assertTrue(all(b["status"] == "recommended" for b in report["briefs"]))
        self.assertEqual(report["distinct_signatures"]["palette"], 3)
        self.assertEqual(report["distinct_signatures"]["layout"], 3)
        self.assertTrue(all(b["metrics"]["coherence_conflicts"] == 0 for b in report["briefs"]))
        self.assertTrue(all(b["metrics"]["performance"] == "unmeasured" for b in report["briefs"]))
        self.assertTrue(all(b["metrics"]["accessibility_checks"] for b in report["briefs"]))

    def test_empty_pending_and_invalid_requests(self):
        engine, db, source = database()
        try:
            brief = json.loads(DATA.read_text(encoding="utf-8"))["briefs"][0]
            request = request_for(brief)
            self.assertNotEqual(recommend_direction(db, request).status, "recommended")
            create_proposal(db, palette(), source.id, "fixture-author")
            result = recommend_direction(db, request)
            self.assertIsNone(result.selected)
            self.assertEqual(result.domains["colour_palette"].status, "insufficient_approved_knowledge")
            self.assertEqual(recommend_direction(db, DirectionRequest(context={})).status,
                             "insufficient_request_context")
        finally:
            db.close()
            engine.dispose()

    def test_preview_contract_and_gates(self):
        engine, db = catalogue()
        try:
            brief = json.loads(DATA.read_text(encoding="utf-8"))["briefs"][0]
            request = request_for(brief)
            result = recommend_direction(db, request).model_dump(mode="json")
            direction = result["selected"]
            self.assertTrue(direction["palette"]["payload"]["attributes"]["themes"])
            self.assertEqual(direction["layout"]["payload"]["attributes"]["steps"][0]["min_width"], 0)
            self.assertTrue(direction["typography"]["decision"]["system"]["roles"])
            self.assertTrue(direction["art_direction"]["evidence"])
            self.assertTrue(direction["components"][0]["payload"]["attributes"]["accessibility"])
            request.forbidden_colours = ["#111111"]
            self.assertIsNone(recommend_direction(db, request).selected)
            request.forbidden_colours = []
            request.capabilities.supported = []
            self.assertEqual(recommend_direction(db, request).status, "capability_limited")
        finally:
            db.close()
            engine.dispose()

    def test_integrity_benchmark(self):
        engine, db = catalogue()
        try:
            brief = json.loads(DATA.read_text(encoding="utf-8"))["briefs"][0]
            self.assertEqual(integrity_checks(db, brief), {
                "empty": "insufficient_approved_knowledge",
                "pending_only": "insufficient_approved_knowledge",
                "forbidden_colour": "no_eligible_candidates",
                "missing_capability": "capability_limited",
                "unverified_asset": "policy_restricted"})
        finally:
            db.close()
            engine.dispose()
