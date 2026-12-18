import copy
import json
import unittest

from pydantic import ValidationError

from app.typography_intelligence.contracts import (
    EvidenceItem, LicenseAssessment, RecommendationExchange, RecommendationRequest,
    RecommendationResponse, ResponsivePlan,
)
from app.typography_intelligence.policy import PermissionDimension, RecommendationStatus, ReviewState

FAMILY = "00000000-0000-4000-8000-000000000001"
SOURCE = {"key": "official", "url": "https://example.org/font", "locator": "Synthetic asset metadata",
          "source_kind": "official_documentation", "checked_on": "2026-01-01"}


def parse(model, data):
    return model.model_validate_json(json.dumps(data))


def response():
    evidence = {"id": "asset-facts", "classification": "verified_fact", "statement": "Synthetic file facts",
                "record_id": FAMILY, "record_kind": "font_family", "review_status": "approved", "asset_key": "regular",
                "claim_path": "assets.0",
                "capabilities": ["weights", "styles", "coverage", "licensing", "availability"],
                "sources": [SOURCE], "confidence": "medium"}
    license = {"eligibility": "eligible", "required_dimensions": ["website"],
               "checks": [{"dimension": d.value, "state": "verified_permitted" if d == PermissionDimension.WEBSITE else "unknown",
                           "evidence_ids": ["asset-facts"] if d == PermissionDimension.WEBSITE else []}
                          for d in PermissionDimension],
               "attribution": {"state": "not_required", "evidence_ids": ["asset-facts"]}}
    selection = {"family": {"record_id": FAMILY, "kind": "font_family", "review_status": "approved"},
                 "asset": {"key": "regular", "kind": "static", "weights": [400], "styles": ["normal"],
                           "coverage": [{"script": "Latn", "languages": ["en"]}],
                           "evidence": {k: ["asset-facts"] for k in ("weights", "styles", "coverage", "licensing", "availability")}},
                 "weight": 400, "style": "normal", "scripts": ["Latn"], "languages": ["en"],
                 "technical": "suitable", "licensing": license}
    roles = [{**copy.deepcopy(selection), "role": r} for r in ("h1", "body")]
    plan = {"scale": "fixed", "base_px": 16, "roles": [
        {"role": r, "size": {"min_px": size, "max_px": size}, "weight": 400, "line_height": 1.5}
        for r, size in (("h1", 32), ("body", 16))], "accessibility_notes": ["Test text resizing"]}
    direction = {"id": "direction-one", "name": "Synthetic direction", "roles": roles, "responsive": plan,
                 "explanations": [{"text": "Synthetic file facts", "classification": "verified_fact",
                                   "evidence_ids": ["asset-facts"]}], "confidence": "medium"}
    return {"status": "recommended", "selected": direction, "evidence": [evidence],
            "catalogue_fingerprint": "a" * 64, "rationale": "Synthetic example"}


class TypographyIntelligenceContractTests(unittest.TestCase):
    def test_request_optional_context_and_validation(self):
        self.assertEqual(parse(RecommendationRequest, {}).usage.commercial, None)
        request = parse(RecommendationRequest, {"organization_type": "Library", "required_scripts": ["Latn"],
            "required_languages": ["en"], "usage": {"commercial": True},
            "responsive": {"viewport_min_px": 360, "viewport_max_px": 1440}})
        self.assertTrue(request.usage.commercial)
        for bad in ({"required_scripts": ["latin"]}, {"required_languages": [""]},
                    {"responsive": {"viewport_min_px": 360}}, {"unexpected": True},
                    {"usage": {"commercial": "false"}},
                    {"preferred_families": [FAMILY], "excluded_families": [FAMILY]}):
            with self.subTest(bad=bad), self.assertRaises(ValidationError):
                parse(RecommendationRequest, bad)

    def test_all_statuses_and_serialization(self):
        for status in RecommendationStatus:
            data = response() if status == RecommendationStatus.RECOMMENDED else {
                "status": status.value, "rationale": "Insufficient evidence", "reason_codes": ["missing-data"]}
            result = parse(RecommendationResponse, data)
            self.assertEqual(RecommendationResponse.model_validate_json(result.model_dump_json()), result)
        with self.assertRaises(ValidationError):
            parse(RecommendationResponse, {"status": "recommended", "rationale": "No selection"})
        with self.assertRaises(ValidationError):
            parse(RecommendationResponse, {"status": "insufficient_approved_knowledge", "rationale": "No reasons"})

    def test_authority_requires_approved_sources(self):
        original = response()["evidence"][0]
        for state in ReviewState:
            if state == ReviewState.APPROVED:
                continue
            for classification in ("verified_fact", "approved_knowledge"):
                with self.subTest(state=state, classification=classification), self.assertRaises(ValidationError):
                    parse(EvidenceItem, {**original, "review_status": state.value, "classification": classification})
        for change in ({"sources": []}, {"record_id": None}, {"review_status": None}, {"claim_path": None},
                       {"sources": [{**SOURCE, "checked_on": None}]}):
            with self.subTest(change=change), self.assertRaises(ValidationError):
                parse(EvidenceItem, {**original, **change})
        for kind in ("design_heuristic", "contextual_judgment", "unknown_or_unverified"):
            parse(EvidenceItem, {"id": "idea", "classification": kind, "statement": "Unverified context"})

    def test_unknown_and_restricted_permissions_do_not_grant_eligibility(self):
        original = response()["selected"]["roles"][0]["licensing"]
        for state in ("unknown", "verified_restricted"):
            data = copy.deepcopy(original)
            data["checks"][0].update(state=state, restrictions=["Limited use"])
            with self.subTest(state=state), self.assertRaises(ValidationError):
                parse(LicenseAssessment, data)
        for change in ({"state": "unknown"}, {"state": "required", "instructions": ["Credit"],
                                             "evidence_ids": ["asset-facts"], "fulfilled": False}):
            data = {**original, "attribution": change}
            with self.assertRaises(ValidationError):
                parse(LicenseAssessment, data)
        data = copy.deepcopy(original)
        data["checks"][0].update(restrictions=["Condition"], conditions_satisfied=False)
        with self.assertRaises(ValidationError):
            parse(LicenseAssessment, data)

    def test_asset_specific_claims_and_support(self):
        for change in ("family", "weight", "style", "axis", "script", "language", "proof", "availability"):
            data = response()
            role = data["selected"]["roles"][0]
            if change == "family":
                role["family"]["kind"] = "pairing"
            elif change == "weight":
                role["weight"] = 700
            elif change == "style":
                role["style"] = "italic"
            elif change == "axis":
                role["axis_values"] = {"wght": 700}
            elif change == "script":
                role["scripts"] = ["Deva"]
            elif change == "language":
                role["languages"] = ["hi"]
            elif change == "proof":
                data["evidence"][0]["asset_key"] = "other-file"
            else:
                data["evidence"][0]["capabilities"].remove("availability")
            with self.subTest(change=change), self.assertRaises(ValidationError):
                parse(RecommendationResponse, data)

    def test_variable_axis_bounds_and_weight(self):
        data = response()
        for role in data["selected"]["roles"]:
            role["asset"].update(kind="variable", axes=[{"tag": "wght", "minimum": 100, "maximum": 900}])
            role["asset"]["evidence"]["axes"] = ["asset-facts"]
            role["weight"] = 500
        data["evidence"][0]["capabilities"].append("axes")
        for role in data["selected"]["responsive"]["roles"]:
            role["weight"] = 500
        parse(RecommendationResponse, data)
        data["selected"]["roles"][0]["axis_values"] = {"wght": 700}
        with self.assertRaises(ValidationError):
            parse(RecommendationResponse, data)

    def test_responsive_constraints(self):
        plan = response()["selected"]["responsive"]
        for change in ("breakpoints", "fluid", "ratio", "duplicate", "size"):
            data = copy.deepcopy(plan)
            if change == "breakpoints":
                data["breakpoints_px"] = [900, 400]
            elif change == "fluid":
                data["scale"] = "fluid"
            elif change == "ratio":
                data["ratio"] = 1.5
            elif change == "duplicate":
                data["roles"].append(data["roles"][0])
            else:
                data["roles"][0]["size"] = {"min_px": 32, "max_px": 48}
            with self.subTest(change=change), self.assertRaises(ValidationError):
                parse(ResponsivePlan, data)

    def test_catalogue_reference_kinds_and_modular_steps(self):
        data = response()
        direction = data["selected"]
        direction["pairing"] = {"record_id": FAMILY, "kind": "pairing", "review_status": "approved"}
        with self.assertRaises(ValidationError):
            parse(RecommendationResponse, data)
        direction.pop("pairing")
        direction["roles"][0]["role_reference"] = {"record_id": FAMILY, "kind": "font_family", "review_status": "approved"}
        with self.assertRaises(ValidationError):
            parse(RecommendationResponse, data)
        plan = response()["selected"]["responsive"]
        plan.update(scale="modular", ratio=2)
        parse(ResponsivePlan, plan)
        plan["roles"][0]["size"] = {"min_px": 27, "max_px": 27}
        with self.assertRaises(ValidationError):
            parse(ResponsivePlan, plan)

    def test_exchange_checks_request_without_generating_decisions(self):
        data = {"request": {"required_scripts": ["Latn"], "required_languages": ["en"]}, "response": response()}
        parse(RecommendationExchange, data)
        for request in ({"required_scripts": ["Taml"]}, {"required_languages": ["ta"]},
                        {"usage": {"commercial": True}}, {"excluded_families": [FAMILY]}):
            with self.subTest(request=request), self.assertRaises(ValidationError):
                parse(RecommendationExchange, {**data, "request": request})

    def test_explanation_cannot_relabel_pending_or_heuristic_evidence(self):
        data = response()
        data["evidence"].append({"id": "pending", "classification": "unknown_or_unverified",
                                 "statement": "Pending research", "record_id": FAMILY, "record_kind": "font_family",
                                 "review_status": "pending_review"})
        data["selected"]["explanations"][0]["evidence_ids"] = ["pending"]
        with self.assertRaises(ValidationError):
            parse(RecommendationResponse, data)
