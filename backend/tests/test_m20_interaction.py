import unittest

from app.m20.contracts import InteractionPayload, M20Request
from app.visual_intelligence.contracts import parse_payload
from app.m20.interaction import recommend_interaction
from visual_fixtures import approve, database, typed


def interaction_data(category="form"):
    data = typed("interaction", "pattern", {"category": category,
        "user_intent": "Submit a service enquiry", "states": ["initial", "success", "error"],
        "transitions": [{"from_state": "initial", "action": "submit", "to_state": "success",
            "feedback": "Show a confirmation."}, {"from_state": "initial", "action": "retry",
            "to_state": "error", "feedback": "Describe the validation error."}],
        "keyboard": ["Submit with Enter and move with Tab."],
        "focus_management": ["Move focus to the error summary when validation fails."],
        "touch": ["Keep the submit target large enough for touch."], "semantic_control": "button",
        "screen_reader_feedback": ["Announce the confirmation and error message."],
        "empty_error_loading": ["Describe empty results, errors and pending submission."],
        "journey_role": "lead_conversion"}, "Enquiry form " + category)
    data["suitability"].update(categories=["saas"], purposes=["product"])
    return data


class InteractionTests(unittest.TestCase):
    def setUp(self):
        self.engine, self.db, self.source = database()
        approve(self.db, self.source, interaction_data())

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_states_and_transitions_are_validated(self):
        data = interaction_data()
        self.assertIsInstance(parse_payload(data), InteractionPayload)
        data["attributes"]["transitions"][0]["to_state"] = "not_declared"
        with self.assertRaises(ValueError):
            parse_payload(data)

    def test_requested_user_task_and_accessible_feedback_are_returned(self):
        approve(self.db, self.source, interaction_data("navigation"))
        request = M20Request(context={"business_category": "saas", "purpose": "product"},
            interaction_needs=["form"])
        result = recommend_interaction(self.db, request)
        self.assertEqual(result.status, "recommended")
        self.assertEqual(result.selected.payload.attributes.category, "form")
        self.assertTrue(any("Enter" in item for item in result.accessibility))

    def test_interaction_journey_step_has_stable_record_reference(self):
        data = interaction_data()
        data["attributes"]["journey_steps"] = [{"order": 0, "user_goal": "Finish setup",
            "interaction_id": "12345678-1234-1234-1234-123456789abc", "completion_signal": "Show the workspace."}]
        payload = parse_payload(data)
        self.assertEqual(payload.references(), [("12345678-1234-1234-1234-123456789abc", payload.domain)])
        data["attributes"]["journey_steps"].append({"order": 0, "user_goal": "Retry", "interaction_id":
            "12345678-1234-1234-1234-123456789abc", "completion_signal": "Show the result."})
        with self.assertRaises(ValueError):
            parse_payload(data)


if __name__ == "__main__":
    unittest.main()
