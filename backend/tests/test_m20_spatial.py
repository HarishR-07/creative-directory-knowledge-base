import unittest

from app.m20.contracts import M20Request
from app.m20.spatial import recommend_spatial
from visual_fixtures import approve, database, typed


def spatial_data(use_case="product_visualisation", category="ecommerce"):
    data = typed("spatial_storytelling", "pattern", {"use_case": use_case, "presentation": "rotatable_view",
        "communication_value": "Inspect the product shape from useful angles.",
        "two_d_alternative": "Use a labelled sequence of product photographs.",
        "use_3d_when": ["Shape inspection materially helps compare the product."],
        "prefer_2d_when": ["The product is visually simple or the device budget is constrained."],
        "model_complexity": "medium", "loading_strategy": ["Load after a deliberate user action."],
        "fallback": "Show a labelled still image.", "keyboard_controls": ["Provide labelled rotate controls."],
        "text_equivalent": "Describe dimensions and product features.",
        "reduced_motion_alternative": "Keep the selected view still."}, "Synthetic spatial option")
    data["suitability"].update(categories=[category], purposes=["product-discovery"])
    data["constraints"] = {"capabilities": ["interactive-3d"]}
    return data


class SpatialSuitabilityTests(unittest.TestCase):
    def setUp(self):
        self.engine, self.db, self.source = database()

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_product_use_case_can_recommend_3d_with_fallbacks(self):
        approve(self.db, self.source, spatial_data())
        request = M20Request(context={"business_category": "ecommerce", "purpose": "product discovery"},
            target_device="desktop", performance_budget="generous", capabilities={"supported": ["interactive-3d"]})
        result = recommend_spatial(self.db, request)
        self.assertEqual(result.status, "recommended")
        self.assertEqual(result.approach, "use_3d")
        self.assertTrue(result.accessibility)
        self.assertTrue(result.performance)

    def test_missing_3d_capability_selects_the_2d_fallback(self):
        approve(self.db, self.source, spatial_data())
        request = M20Request(context={"business_category": "ecommerce", "purpose": "product discovery"},
            target_device="desktop", performance_budget="standard")
        result = recommend_spatial(self.db, request)
        self.assertEqual(result.status, "recommended")
        self.assertEqual(result.approach, "prefer_2d")
        self.assertIn("capability", result.reasons[0])

    def test_mobile_performance_constraints_prefer_2d(self):
        approve(self.db, self.source, spatial_data())
        request = M20Request(context={"business_category": "ecommerce", "purpose": "product discovery"},
            target_device="mobile", performance_budget="constrained")
        result = recommend_spatial(self.db, request)
        self.assertEqual(result.status, "recommended")
        self.assertEqual(result.approach, "prefer_2d")
        self.assertEqual(result.alternative_text, "Use a labelled sequence of product photographs.")

    def test_unrelated_3d_candidate_is_rejected_in_favor_of_2d(self):
        approve(self.db, self.source, spatial_data("brand_experience", "creative-studio"))
        request = M20Request(context={"business_category": "healthcare", "purpose": "patient education"})
        result = recommend_spatial(self.db, request)
        self.assertEqual(result.status, "no_eligible_candidates")
        self.assertEqual(result.approach, "prefer_2d")
        self.assertIn("2D", result.alternative_text)


if __name__ == "__main__":
    unittest.main()
