import unittest

from app.m20.contracts import (CompositionPayload, InteractionPayload, M20Request, MotionPayload,
                               SpatialPayload)
from app.m20.integrated_contracts import IntegratedExperienceRequest
from app.m20.service import recommend_interaction, recommend_integrated, recommend_motion, recommend_spatial
from app.visual_intelligence.direction import DirectionRequest
from app.visual_intelligence.catalogue import approved_snapshot, create_proposal
from app.visual_intelligence.contracts import Domain, parse_payload
from visual_fixtures import approve, database, typed


def base(domain, kind, attributes, name):
    data = typed(domain, kind, attributes, name)
    data["suitability"].update(categories=["saas"], purposes=["product"])
    return data


def motion_data():
    return base("motion", "technique", {
        "category": "button_feedback", "purpose": "confirm-action", "trigger": "activation",
        "duration_ms": 160, "easing": "ease-out", "repetition": "once", "playback": "state_driven",
        "reduced_motion_alternative": "Change the button label and state without movement.",
        "accessibility": ["Never encode success through movement alone."],
        "performance": ["Animate opacity and transform only."],
        "responsive": ["Keep duration brief on touch devices."],
    }, "Button confirmation")


class M20ContractTests(unittest.TestCase):
    def setUp(self):
        self.engine, self.db, self.source = database()

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_motion_schema_and_optional_properties(self):
        payload = parse_payload(motion_data())
        self.assertIsInstance(payload, MotionPayload)
        self.assertIsNone(payload.attributes.delay_ms)
        malformed = motion_data()
        malformed["attributes"]["duration_ms"] = 7000
        with self.assertRaises(ValueError):
            parse_payload(malformed)

    def test_interaction_state_edges_are_declared(self):
        data = base("interaction", "pattern", {
            "category": "form", "user_intent": "Submit an enquiry", "states": ["initial", "success"],
            "transitions": [{"from_state": "initial", "action": "submit", "to_state": "success",
                             "feedback": "Show a confirmation."}],
            "keyboard": ["Submit with Enter."], "focus_management": ["Move focus to confirmation."],
            "touch": ["Use a full-size semantic button."], "semantic_control": "button",
            "screen_reader_feedback": ["Announce the successful submission."],
            "journey_role": "lead-conversion",
        }, "Enquiry submission")
        self.assertIsInstance(parse_payload(data), InteractionPayload)
        data["attributes"]["transitions"][0]["to_state"] = "error"
        with self.assertRaises(ValueError):
            parse_payload(data)

    def test_interaction_recommendation_exposes_accessible_behavior(self):
        data = base("interaction", "pattern", {
            "category": "form", "user_intent": "Submit a service enquiry", "states": ["initial", "success"],
            "transitions": [{"from_state": "initial", "action": "submit", "to_state": "success",
                             "feedback": "Show a confirmation."}],
            "keyboard": ["Submit with Enter."], "focus_management": ["Move focus to confirmation."],
            "touch": ["Provide a large semantic button."], "semantic_control": "button",
            "screen_reader_feedback": ["Announce the confirmation."],
            "journey_role": "lead-conversion",
        }, "Enquiry form")
        data["suitability"].update(categories=["ecommerce"], purposes=["product"])
        approve(self.db, self.source, data)
        request = M20Request(context={"business_category": "ecommerce", "purpose": "product"},
                             interaction_needs=["form"])
        result = recommend_interaction(self.db, request)
        self.assertEqual(result.status, "recommended")
        self.assertIn("Submit with Enter.", result.accessibility)

    def test_3d_contract_requires_2d_and_accessible_fallbacks(self):
        data = base("spatial_storytelling", "pattern", {
            "use_case": "product_visualisation", "presentation": "rotatable_view",
            "communication_value": "Inspect a configurable object from multiple angles.",
            "two_d_alternative": "Use a labelled image sequence with selectable views.",
            "use_3d_when": ["The shape materially affects the purchase decision."],
            "prefer_2d_when": ["The item is visually simple."], "model_complexity": "medium",
            "loading_strategy": ["Load after user intent."], "fallback": "Show a labelled still image.",
            "keyboard_controls": ["Provide labelled rotate controls."],
            "text_equivalent": "Describe product dimensions and configurable features.",
            "reduced_motion_alternative": "Keep the selected static view."}, "Product exploration")
        self.assertIsInstance(parse_payload(data), SpatialPayload)
        del data["attributes"]["two_d_alternative"]
        with self.assertRaises(ValueError):
            parse_payload(data)

    def test_proposals_are_pending_and_approved_snapshot_excludes_them(self):
        row = create_proposal(self.db, motion_data(), self.source.id, "author")
        self.assertEqual(row.review_status, "pending_review")
        self.assertNotIn(row.id, approved_snapshot(self.db, [Domain.MOTION]))
        approved_data = motion_data()
        approved_data["name"] = "Approved button confirmation"
        approved = approve(self.db, self.source, approved_data)
        self.assertIn(approved.id, approved_snapshot(self.db, [Domain.MOTION]))

    def test_motion_recommendation_honors_reduced_motion(self):
        approve(self.db, self.source, motion_data())
        request = M20Request(context={"business_category": "saas", "purpose": "product"},
                             reduced_motion=True)
        result = recommend_motion(self.db, request)
        self.assertEqual(result.status, "recommended")
        self.assertTrue(any("alternative" in item.casefold() for item in result.accessibility))

    def test_spatial_recommendation_can_choose_2d_under_constraint(self):
        data = base("spatial_storytelling", "pattern", {
            "use_case": "product_visualisation", "presentation": "rotatable_view",
            "communication_value": "Inspect the product form.",
            "two_d_alternative": "Use three labelled product views.",
            "use_3d_when": ["Form inspection is important."], "prefer_2d_when": ["Mobile data is limited."],
            "loading_strategy": ["Load on demand."], "fallback": "Use a still image.",
            "keyboard_controls": ["Use labelled view controls."], "text_equivalent": "Describe the product.",
            "reduced_motion_alternative": "Keep a static view."}, "Product model")
        data["suitability"].update(categories=["ecommerce"], purposes=["product"])
        approve(self.db, self.source, data)
        request = M20Request(context={"business_category": "ecommerce", "purpose": "product"},
                             target_device="mobile", performance_budget="constrained")
        result = recommend_spatial(self.db, request)
        self.assertEqual(result.approach, "prefer_2d")
        self.assertIn("2D", result.reasons[0])
        self.assertEqual(result.status, "recommended")
        self.assertEqual(result.alternative_text, "Use three labelled product views.")

    def test_composition_requires_narrative_bounds_and_limits_intensity(self):
        data = base("experience_composition", "composition", {
            "beats": [
                {"order": 0, "phase": "opening", "intent": "Establish context", "motion_intensity": "still"},
                {"order": 1, "phase": "discovery", "intent": "Explain the offer", "motion_intensity": "subtle"},
                {"order": 2, "phase": "conversion", "intent": "Invite an enquiry", "motion_intensity": "still"},
            ],
            "pacing": ["Allow reading pauses."], "hierarchy": ["Keep the enquiry action clear."],
            "reduced_motion_sequence": ["Static opening", "Readable details", "Clear enquiry action"],
        }, "Product narrative")
        self.assertIsInstance(parse_payload(data), CompositionPayload)
        data["attributes"]["beats"][2]["order"] = 0
        with self.assertRaises(ValueError):
            parse_payload(data)

    def test_cross_domain_context_conflict_is_explicit(self):
        request = IntegratedExperienceRequest(
            visual=DirectionRequest(context={"business_category": "education", "purpose": "editorial"}),
            experience=M20Request(context={"business_category": "saas", "purpose": "product"}),
        )
        result = recommend_integrated(self.db, request)
        self.assertEqual(result.status, "policy_restricted")
        self.assertEqual(result.checks[0].state, "conflict")

    def test_m20_api_uses_existing_admin_authentication(self):
        from fastapi.testclient import TestClient
        from app.main import app
        client = TestClient(app)
        self.assertEqual(client.post("/api/v1/motion/recommend", json={}).status_code, 401)
        self.assertEqual(client.post("/api/v1/creative/experience", json={}).status_code, 401)


if __name__ == "__main__":
    unittest.main()
