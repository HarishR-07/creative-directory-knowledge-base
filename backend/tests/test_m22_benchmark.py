import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class M22BenchmarkTests(unittest.TestCase):
    def test_fifteen_briefs_and_outputs_are_repeatably_stored(self):
        inputs = json.loads((ROOT / "data/benchmarks/m22_design_briefs.v1.json").read_text(encoding="utf-8"))
        report = json.loads((ROOT / "data/benchmarks/m22_design_benchmark_report.v1.json").read_text(encoding="utf-8"))
        self.assertEqual(len(inputs["cases"]), 15)
        self.assertTrue(all(row["scenario_type"] == "fictional_internal_test_brief" for row in inputs["cases"]))
        self.assertEqual(report["case_count"], 15)
        self.assertEqual({row["brief_id"] for row in report["results"]}, {row["id"] for row in inputs["cases"]})
        self.assertGreaterEqual(report["distinct_direction_names"], 2)
        for row in report["results"]:
            self.assertEqual(row["selected_direction_id"], row["output"]["selected_direction"]["direction_id"])
            evaluation = row["evaluation"]
            self.assertEqual(evaluation["human_review_status"], "pending")
            self.assertTrue(all(value is None for value in evaluation["human_scores_1_to_10"].values()))
            self.assertEqual(len(evaluation["automated_checks"]), 10)
            self.assertEqual(row["output"]["quality_assessment"]["directly_supported_count"], 0)


if __name__ == "__main__":
    unittest.main()
