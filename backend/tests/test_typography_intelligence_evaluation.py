"""Stage C integration tests use isolated M16-approved synthetic records."""
import copy
import json
from pathlib import Path
import unittest

from sqlalchemy import create_engine, select, update
from sqlalchemy.orm import Session

from app.db import Base
from app.models import AuditLog, DesignIntelligenceRecord, Source
from app.review_service import apply_review
from app.schemas import ReviewDecision
from app.typography_catalogue import create_typography_record
from app.typography_intelligence.contracts import RecommendationRequest
from app.typography_intelligence.eligibility import AxisNeed, EvaluationOptions, RoleNeed, UseConfirmation
from app.typography_intelligence.evaluation import EvaluationReport, evaluate_typography
from app.typography_intelligence.ranking import ScoringPolicy

EXAMPLES = Path(__file__).resolve().parents[2] / "docs/milestones/M17_STAGE_B_EXAMPLES.json"


class TypographyEvaluationTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        self.source = Source(name="Synthetic", url="https://example.org/typography")
        self.db.add(self.source)
        self.db.commit()
        self.examples = json.loads(EXAMPLES.read_text(encoding="utf-8"))
        self.approval = ReviewDecision(status="approved", note="Inspected synthetic evidence",
            source_inspected=True, claim_supported=True, classification_appropriate=True, limitations_accurate=True)
        self.options = EvaluationOptions(supported_formats=["woff2"], deployment="self_hosted")
        self.request = RecommendationRequest(website_purpose="editorial", usage={"commercial": True},
            required_scripts=["Latn"], required_languages=["en"])

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def payload(self, kind):
        p = copy.deepcopy(next(x for x in self.examples if x["kind"] == kind))
        p["provenance"]["basis"] = "editorial_judgment"
        p["provenance"]["claims"][0]["basis"] = "editorial_judgment"
        if kind == "font_family":
            p["provenance"]["sources"][0].update(source_kind="official_documentation", checked_on="2026-01-01")
            p["provenance"]["claims"][0]["field_path"] = "canonical_name"
            p["provenance"]["claims"].extend([
                {"field_path": "assets.0", "basis": "official_documentation", "source_keys": ["example"]},
                {"field_path": "intended_usage", "basis": "editorial_judgment"},
                {"field_path": "classifications", "basis": "editorial_judgment"},
            ])
            p["provenance"]["sources"].append({"key": "license", "url": "https://example.org/license",
                "locator": "Synthetic license", "source_kind": "official_license", "checked_on": "2026-01-01"})
            p["assets"][0]["coverage"] = [{"script": "Latn", "languages": ["en"], "coverage": "documented",
                                           "source_keys": ["example"]}]
            p["assets"][0]["licensing"] = {"name": "Synthetic terms", "license_url": "https://example.org/license",
                **{k: {"state": "verified_permitted", "source_keys": ["license"]}
                   for k in ("website", "commercial_website", "self_hosting", "redistribution", "modification")},
                "attribution": {"state": "not_required", "source_keys": ["license"]}}
        return p

    def create(self, title, payload, approve=True):
        row = create_typography_record(self.db, title=title, payload=payload, source_id=self.source.id, actor="researcher")
        if approve:
            apply_review(self.db, "design", row, self.approval, "reviewer")
        return row

    def setup_classes(self):
        self.create("Example serif", self.payload("classification"))
        p = self.payload("classification")
        p.update(code="example-sans", label="Example sans")
        self.create("Example sans", p)

    def family(self, name, classification="example-serif", usage=None, mutate=None, approve=True):
        p = self.payload("font_family")
        p.update(canonical_name=name, classifications=[classification], intended_usage=usage or ["display", "body-text"])
        if mutate:
            mutate(p)
        return self.create(name, p, approve)

    def setup_families(self):
        self.setup_classes()
        return (self.family("Heading family", usage=["display", "editorial"]),
                self.family("Body family", "example-sans", ["body-text", "interface"]))

    def evaluate(self, request=None, options=None, policy=None):
        return evaluate_typography(self.db, request or self.request, options or self.options, policy)

    def test_empty_and_pending_do_not_leak_or_write(self):
        self.setup_classes()
        pending = self.family("Pending family", approve=False)
        before = self.db.scalar(select(AuditLog.id).where(AuditLog.entity_id == pending.id))
        result = self.evaluate()
        self.assertEqual(result.status, "insufficient_approved_knowledge")
        self.assertEqual(result.notice.status, "insufficient_approved_knowledge")
        self.assertEqual(result.heading + result.body + result.pairs, [])
        self.assertEqual(pending.review_status, "pending_review")
        self.assertEqual(before, self.db.scalar(select(AuditLog.id).where(AuditLog.entity_id == pending.id)))

    def test_ranked_and_generated_pairs_are_deterministic(self):
        heading, body = self.setup_families()
        a, b = self.evaluate(), self.evaluate()
        self.assertEqual(a.model_dump_json(), b.model_dump_json())
        self.assertEqual(a.status, "evaluated")
        self.assertEqual(a.heading[0].eligibility.family_id, heading.id)
        self.assertEqual(a.body[0].eligibility.family_id, body.id)
        self.assertEqual(a.pairs[0].origin, "generated_heuristic")
        self.assertIsNone(a.pairs[0].pairing_record_id)
        self.assertEqual(a.pairs[0].judgment_basis, "system_heuristic")
        for c in a.heading + a.body:
            self.assertAlmostEqual(c.score.total, sum(p.points for p in c.score.parts))
        ids = {e.id for e in a.evidence}
        self.assertTrue(all(id in ids for c in a.heading + a.body for p in c.score.parts for id in p.evidence_ids))
        self.assertEqual(EvaluationReport.model_validate_json(a.model_dump_json()), a)

    def test_approved_pairing_and_invalid_reference(self):
        h, b = self.setup_families()
        p = self.payload("pairing")
        p["primary"]["family_id"], p["primary"]["roles"] = h.id, ["h1"]
        p["secondary"]["family_id"], p["secondary"]["roles"] = b.id, ["body"]
        pair = self.create("Approved pair", p)
        result = self.evaluate()
        self.assertEqual(result.pairs[0].origin, "approved_record")
        self.assertEqual(result.pairs[0].pairing_record_id, pair.id)
        self.db.execute(update(DesignIntelligenceRecord).where(DesignIntelligenceRecord.id == b.id)
                        .values(review_status="archived"))
        self.db.commit()
        result = self.evaluate()
        self.assertFalse(result.pairs)
        self.assertNotIn(b.id, {c.eligibility.family_id for c in result.heading + result.body})

    def test_invalid_evidence_and_missing_attestation_excluded(self):
        h, b = self.setup_families()
        audit = self.db.scalar(select(AuditLog).where(AuditLog.entity_id == h.id,
            AuditLog.action == "design_intelligence_record.reviewed"))
        audit.details = {**audit.details, "confirmations": {}}
        self.db.execute(update(DesignIntelligenceRecord).where(DesignIntelligenceRecord.id == b.id)
                        .values(record_data={"kind": "font_family"}))
        self.db.commit()
        self.assertEqual(self.evaluate().status, "insufficient_approved_knowledge")

    def test_asset_specific_coverage_and_capabilities(self):
        self.setup_classes()
        def mutate(p):
            other = copy.deepcopy(p["assets"][0])
            other.update(key="other-file", kind="static", weights=[400], axes=[], optical_sizing=False,
                         coverage=[{"script": "Cyrl", "languages": ["ru"], "coverage": "documented", "source_keys": ["example"]}])
            p["assets"].append(other)
            p["provenance"]["claims"].append({"field_path": "assets.1", "basis": "official_documentation",
                                               "source_keys": ["example"]})
        self.family("Mixed files", mutate=mutate)
        opts = EvaluationOptions(supported_formats=["woff2"], deployment="self_hosted",
            heading=RoleNeed(role="h1", weight=550, kind="variable", axes=[AxisNeed(tag="wght", minimum=400, maximum=700)]))
        req = self.request.model_copy(update={"required_scripts": ["Cyrl"], "required_languages": ["ru"]})
        result = self.evaluate(req, opts)
        self.assertFalse(result.heading)
        self.assertTrue(any(e.asset_key == "other-file" and e.role == "h1" and e.outcome == "ineligible"
                            for e in result.excluded))
        self.assertTrue(any(e.asset_key != "other-file" and e.role == "h1" for e in result.excluded))

    def test_license_states_and_deployment(self):
        self.setup_classes()
        def restricted(p):
            p["assets"][0]["licensing"]["self_hosting"] = {"state": "verified_restricted",
                "source_keys": ["license"], "restrictions": ["No self-hosting"]}
        self.family("Restricted", mutate=restricted)
        def unknown(p):
            p["assets"][0]["licensing"]["commercial_website"] = {"state": "unknown"}
        self.family("Unknown", mutate=unknown)
        self.family("Permitted")
        result = self.evaluate()
        self.assertEqual(len(result.heading), 1)
        states = {e.licensing.state.value for e in result.excluded}
        self.assertEqual(states, {"restricted", "unknown"})
        hosted = self.evaluate(options=EvaluationOptions(supported_formats=["woff2"], deployment="hosted_service"))
        self.assertEqual(len(hosted.heading), 2)
        missing = self.evaluate(options=EvaluationOptions(supported_formats=["woff2"]))
        self.assertFalse(missing.heading)
        self.assertEqual(missing.status, "insufficient_approved_knowledge")

    def test_conditions_and_commercial_unknown(self):
        self.setup_classes()
        def mutate(p):
            p["assets"][0]["licensing"]["website"]["restrictions"] = ["Retain notices"]
            p["assets"][0]["licensing"]["attribution"] = {"state": "required", "source_keys": ["license"],
                                                         "instructions": ["Credit author"]}
        row = self.family("Conditional", mutate=mutate)
        self.assertFalse(self.evaluate().heading)
        options = self.options.model_copy(update={"confirmations": [UseConfirmation(family_id=row.id,
            asset_key="example-variable", restrictions_satisfied=True, attribution_fulfilled=True)]})
        self.assertTrue(self.evaluate(options=options).heading)
        self.assertFalse(self.evaluate(self.request.model_copy(update={"usage": type(self.request.usage)()}), options).heading)

    def test_context_ties_preferences_and_policy(self):
        self.setup_classes()
        a = self.family("One", usage=["display", "body-text", "editorial"])
        b = self.family("Two", usage=["display", "body-text", "editorial"])
        req = self.request.model_copy(update={"preferred_families": [b.id]})
        result = self.evaluate(req)
        self.assertEqual(result.body[0].eligibility.family_id, b.id)
        self.assertIn("preference", result.body[0].comparison)
        tied = self.evaluate()
        self.assertEqual([c.eligibility.family_id for c in tied.body], sorted([a.id, b.id]))
        custom = self.evaluate(req, policy=ScoringPolicy(preference=0))
        self.assertEqual(custom.scoring_policy.preference, 0)
        self.assertEqual(self.evaluate(RecommendationRequest()).status, "insufficient_request_context")

    def test_unknown_coverage_format_and_exclusions(self):
        self.setup_classes()
        def mutate(p):
            p["assets"][0]["coverage"] = [{"script": "Latn", "coverage": "partial", "source_keys": ["example"]}]
        row = self.family("Partial", mutate=mutate)
        result = self.evaluate()
        self.assertFalse(result.heading)
        self.assertTrue(all(e.technical == "unknown" for e in result.excluded))
        self.assertFalse(self.evaluate(self.request.model_copy(update={"excluded_families": [row.id]})).heading)
        self.assertFalse(self.evaluate(options=EvaluationOptions(supported_formats=["ttf"], deployment="self_hosted")).heading)

    def test_axis_and_request_validation(self):
        with self.assertRaises(ValueError):
            AxisNeed(tag="wght", minimum=700, maximum=400)
        with self.assertRaises(ValueError):
            RoleNeed(role="h1", kind="static", axes=[AxisNeed(tag="wght", minimum=400, maximum=700)])
        with self.assertRaises(ValueError):
            EvaluationOptions(heading=RoleNeed(role="body"))
        with self.assertRaises(ValueError):
            ScoringPolicy(role=-1)

    def test_accessibility_and_conflicting_deployment_fail_closed(self):
        self.setup_families()
        req = self.request.model_copy(update={"accessibility_constraints": ["Verify text zoom"]})
        self.assertFalse(self.evaluate(req).heading)
        req = self.request.model_copy(update={"deployment_context": "hosted_service"})
        self.assertFalse(self.evaluate(req).heading)

    def test_missing_role_evidence_cannot_be_ranked(self):
        self.setup_classes()
        def mutate(p):
            p["provenance"]["claims"] = [c for c in p["provenance"]["claims"]
                                            if c["field_path"] != "intended_usage"]
        self.family("No role proof", mutate=mutate)
        report = self.evaluate()
        self.assertFalse(report.heading or report.body or report.pairs)
        self.assertTrue(any(g.name == "role_intent" for e in report.excluded for g in e.gates))

    def test_pair_requires_documented_shared_script(self):
        self.setup_classes()
        self.family("Latin heading", usage=["display"])
        def mutate(p):
            p["assets"][0]["coverage"] = [{"script": "Cyrl", "coverage": "documented", "source_keys": ["example"]}]
        self.family("Cyrillic body", "example-sans", ["body-text"], mutate)
        req = self.request.model_copy(update={"required_scripts": [], "required_languages": []})
        report = self.evaluate(req)
        self.assertTrue(report.heading and report.body)
        self.assertFalse(report.pairs)

    def test_missing_asset_documentation_and_weight_fail_closed(self):
        self.setup_classes()
        def mutate(p):
            p["provenance"]["sources"][0].pop("checked_on")
        self.family("Undated", mutate=mutate)
        report = self.evaluate()
        self.assertFalse(report.heading)
        self.assertTrue(any(g.state == "unknown" for e in report.excluded for g in e.gates))
        options = EvaluationOptions(supported_formats=["woff2"], deployment="self_hosted",
                                    heading=RoleNeed(role="h1", weight=900))
        self.assertTrue(all(e.outcome == "ineligible" for e in self.evaluate(options=options).excluded if e.role == "h1"))

    def test_audience_heuristics_are_explicit_and_configurable(self):
        self.setup_classes()
        self.family("Code", usage=["display", "body-text", "code"])
        req = self.request.model_copy(update={"audience": ["developers"]})
        score = self.evaluate(req).body[0].score
        part = next(p for p in score.parts if p.dimension == "audience")
        self.assertEqual(part.points, 8)
        self.assertIn("heuristic", part.reason)
        score = self.evaluate(req, policy=ScoringPolicy(audience_usage={})).body[0].score
        self.assertEqual(next(p for p in score.parts if p.dimension == "audience").points, 0)

    def test_repeated_evaluation_does_not_change_records_or_audit(self):
        self.setup_families()
        def snapshot():
            return (self.db.execute(select(DesignIntelligenceRecord.id, DesignIntelligenceRecord.review_status,
                                           DesignIntelligenceRecord.record_data).order_by(DesignIntelligenceRecord.id)).all(),
                    self.db.execute(select(AuditLog.id, AuditLog.details).order_by(AuditLog.id)).all())
        before = snapshot()
        self.evaluate()
        self.evaluate()
        self.assertEqual(before, snapshot())

    def test_requested_subset_version_and_role_evidence(self):
        self.setup_classes()
        def mutate(p):
            p["assets"][0].update(subset="latin", asset_version="2.1")
        row = self.family("Versioned", mutate=mutate)
        opts = self.options.model_copy(update={"heading": RoleNeed(role="h1", subset="latin", asset_version="2.1")})
        self.assertEqual(self.evaluate(options=opts).heading[0].eligibility.family_id, row.id)
        opts = self.options.model_copy(update={"heading": RoleNeed(role="h1", subset="cyrillic")})
        self.assertFalse(self.evaluate(options=opts).heading)
        direct = self.payload("role")
        direct["style"]["family_id"] = row.id
        direct["style"]["role"] = "h1"
        direct["provenance"]["claims"].append({"field_path": "style", "basis": "editorial_judgment"})
        self.create("Heading definition", direct)
        score = self.evaluate().heading[0].score
        self.assertEqual(next(p.points for p in score.parts if p.dimension == "role"), 30)


if __name__ == "__main__":
    unittest.main()
