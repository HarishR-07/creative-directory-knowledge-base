import unittest

from app.m20.contracts import M20Request
from app.m20.composition import recommend_composition
from app.visual_intelligence.contracts import parse_payload
from visual_fixtures import approve, database, typed


def composition_data():
    data = typed("experience_composition", "composition", {"beats": [
        {"order": 0, "phase": "opening", "intent": "Establish the product context", "motion_intensity": "still"},
        {"order": 1, "phase": "discovery", "intent": "Explain key features", "motion_intensity": "subtle"},
        {"order": 2, "phase": "interaction", "intent": "Let the user compare plans", "motion_intensity": "still"},
        {"order": 3, "phase": "conversion", "intent": "Invite a trial", "motion_intensity": "still"}],
        "pacing": ["Keep reading pauses between sections."],
        "hierarchy": ["Keep the trial action visually primary."],
        "conflicts": [], "reduced_motion_sequence": ["Static opening", "Readable feature list",
            "Functional comparison", "Clear trial action"]}, "Synthetic product journey")
    data["suitability"].update(categories=["saas"], purposes=["product"])
    return data


class ExperienceCompositionTests(unittest.TestCase):
    def setUp(self):
        self.engine, self.db, self.source = database()

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_composition_has_bounded_narrative_and_stillness(self):
        data = composition_data()
        self.assertEqual(len(parse_payload(data).attributes.beats), 4)
        data["attributes"]["beats"][3]["phase"] = "discovery"
        with self.assertRaises(ValueError):
            parse_payload(data)

    def test_composition_recommendation_preserves_sequence_and_fallback(self):
        approve(self.db, self.source, composition_data())
        request = M20Request(context={"business_category": "saas", "purpose": "product"},
            target_device="tablet")
        result = recommend_composition(self.db, request)
        self.assertEqual(result.status, "recommended")
        self.assertEqual([b.order for b in result.selected.payload.attributes.beats], [0, 1, 2, 3])
        self.assertTrue(result.accessibility)
        self.assertTrue(result.responsive)


if __name__ == "__main__":
    unittest.main()
