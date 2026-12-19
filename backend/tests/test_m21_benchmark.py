import unittest

from scripts.evaluate_m21 import BASELINE, DIMENSIONS, run


class BenchmarkTests(unittest.TestCase):
    def test_real_pipeline_without_synthetic_approvals(self):
        result = run()
        self.assertEqual([c["id"] for c in result["cases"]], list("ABCDEFGHI"))
        self.assertEqual(result["inventory"]["knowledge_by_state"].get("approved", 0), 0)
        for case in result["cases"]:
            self.assertEqual(set(case["structural_proxy_scores"]), set(DIMENSIONS))
            self.assertTrue(all(1 <= n <= 10 for n in case["structural_proxy_scores"].values()))
            self.assertEqual(case["quality"]["directly_supported_count"], 0)
            self.assertNotEqual(case["spatial_status"], "recommended")
            self.assertEqual(case["spatial_approach"], "prefer_2d")
        self.assertEqual(len(BASELINE), 3)
