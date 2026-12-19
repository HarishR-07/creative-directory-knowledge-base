import unittest

from app.m20.contracts import M20Request
from app.m20.integrated_contracts import IntegratedExperienceRequest
from app.m20.integration import recommend_integrated
from app.visual_intelligence.direction import DirectionRequest
from visual_fixtures import database


class IntegratedExperienceTests(unittest.TestCase):
    def setUp(self):
        self.engine, self.db, _ = database()

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_inconsistent_visual_and_m20_context_is_restricted(self):
        request = IntegratedExperienceRequest(
            visual=DirectionRequest(context={"business_category": "education", "purpose": "editorial",
                "audience": ["learners"], "personality": ["calm"]}, primary_conversion="Apply"),
            experience=M20Request(context={"business_category": "saas", "purpose": "product",
                "audience": ["buyers"], "personality": ["bold"], "primary_conversion": "Buy"}),
        )
        result = recommend_integrated(self.db, request)
        self.assertEqual(result.status, "policy_restricted")
        self.assertEqual(result.visual.status, "policy_restricted")
        self.assertIsNone(result.visual.selected)
        self.assertTrue(result.conflicts)

    def test_aligned_context_preserves_partial_results_and_checks(self):
        context = {"business_category": "education", "business_description": "Learning service",
            "purpose": "learning", "audience": ["learners"], "personality": ["calm"],
            "primary_conversion": "Enroll"}
        request = IntegratedExperienceRequest(
            visual=DirectionRequest(context=context, primary_conversion="Enroll"),
            experience=M20Request(context=context),
        )
        result = recommend_integrated(self.db, request)
        self.assertEqual(result.status, "insufficient_request_context")
        self.assertEqual(result.checks[0].state, "pass")
        self.assertEqual(result.motion.status, "insufficient_approved_knowledge")


if __name__ == "__main__":
    unittest.main()
