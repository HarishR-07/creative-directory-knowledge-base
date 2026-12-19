import unittest

from app.visual_intelligence.components import ComponentRequest, component_selection
from app.visual_intelligence.contracts import parse_payload
from visual_fixtures import database, approve, layout, typed


def component_data(kind="button", interaction_id=None):
    return typed("component_pattern", "component", {"component_type": kind, "semantic_purpose": "Act",
        "treatment": "outlined", "slots": [{"name": "label", "required": True, "purpose": "Action name"}],
        "allowed_layouts": ["content-first"], "colour_roles": ["primary"], "typography_roles": ["button"],
        "spacing_tokens": ["small"], "responsive_rules": ["Allow label wrapping"],
        "accessibility": ["Visible focus"], "interaction_id": interaction_id}, "Synthetic " + kind)


def interaction_data():
    return typed("interface_pattern", "interaction", {"states": ["default", "focus", "error"],
        "transitions": [{"origin": "default", "event": "focus", "target": "focus"}],
        "keyboard": ["Use native keyboard activation"], "focus_visible": True,
        "announces_errors": True})


class ComponentTests(unittest.TestCase):
    def setUp(self):
        self.engine, self.db, self.source = database()
        self.request = ComponentRequest(context={"purpose": "editorial"}, component_type="button")

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_states_and_transitions(self):
        data = interaction_data()
        data["attributes"]["announces_errors"] = False
        with self.assertRaises(ValueError):
            parse_payload(data)
        data = interaction_data()
        data["attributes"]["transitions"][0]["target"] = "loading"
        with self.assertRaises(ValueError):
            parse_payload(data)

    def test_selection_and_layout(self):
        self.assertEqual(component_selection(self.db, self.request).decision.status, "insufficient_approved_knowledge")
        interaction = approve(self.db, self.source, interaction_data())
        approve(self.db, self.source, component_data(interaction_id=interaction.id))
        self.assertEqual(component_selection(self.db, self.request).decision.status, "recommended")
        row = approve(self.db, self.source, layout())
        self.request.layout_id = row.id
        a = component_selection(self.db, self.request)
        self.assertEqual(a.decision.status, "recommended")
        self.assertEqual(a.model_dump_json(), component_selection(self.db, self.request).model_dump_json())
        self.request.component_type = "form"
        self.assertEqual(component_selection(self.db, self.request).decision.status, "no_eligible_candidates")

    def test_modal_focus_requirements(self):
        interaction = approve(self.db, self.source, interaction_data())
        with self.assertRaises(ValueError):
            approve(self.db, self.source, component_data("modal", interaction.id))

    def test_layout_and_slot_validation(self):
        data = component_data("card")
        data["attributes"]["slots"] *= 2
        with self.assertRaises(ValueError):
            parse_payload(data)
        self.request.layout_id = "00000000-0000-0000-0000-000000000000"
        self.assertEqual(component_selection(self.db, self.request).decision.status, "no_eligible_candidates")
