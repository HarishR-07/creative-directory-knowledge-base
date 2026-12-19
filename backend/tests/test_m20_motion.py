import unittest

from app.m20.contracts import M20Request
from app.m20.motion import recommend_motion
from visual_fixtures import approve, database, typed


def motion_data():
    data = typed("motion", "technique", {"category": "button_feedback", "purpose": "confirm_action",
        "trigger": "activation", "duration_ms": 160, "easing": "ease-out", "repetition": "once",
        "playback": "state_driven", "reduced_motion_alternative": "Use a static label and state change.",
        "accessibility": ["Never encode success through movement alone."],
        "performance": ["Animate opacity and transform only."],
        "responsive": ["Keep the response brief on touch devices."]}, "Synthetic button confirmation")
    data["suitability"].update(categories=["saas"], purposes=["product"])
    return data


class MotionRecommendationTests(unittest.TestCase):
    def setUp(self):
        self.engine, self.db, self.source = database()
        approve(self.db, self.source, motion_data())

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_reduced_motion_and_context_are_respected(self):
        request = M20Request(context={"business_category": "saas", "purpose": "product"},
                             reduced_motion=True, target_device="mobile")
        result = recommend_motion(self.db, request)
        self.assertEqual(result.status, "recommended")
        self.assertTrue(any("alternative" in item.casefold() for item in result.accessibility))
        self.assertTrue(any("touch" in item.casefold() for item in result.responsive))

    def test_no_approved_knowledge_returns_insufficiency(self):
        engine, db, _ = database()
        try:
            request = M20Request(context={"business_category": "saas", "purpose": "product"})
            result = recommend_motion(db, request)
            self.assertEqual(result.status, "insufficient_approved_knowledge")
            self.assertIsNone(result.selected)
        finally:
            db.close()
            engine.dispose()


if __name__ == "__main__":
    unittest.main()
