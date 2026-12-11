import copy
import hashlib
import json
from pathlib import Path
import re
import sys
import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend" / "scripts"))

from aggregate_m15_human_evaluation import aggregate, validate_scorecard
from prepare_m15_human_evaluation import (
    CRITERIA, _scorecard_template, _assert_m14_reproduction, build_version_mapping,
)
from app.creative_engine.evaluation import evaluate_real_brand_strategies
from app.db import Base

CASE_IDS = [f"case-{number:02d}" for number in range(1, 9)]
EXPECTED_ARTIFACT_HASHES = {
    "data/benchmarks/real_brand_cases.json": "e75743136f7fd311d794046bea2c42a2287c0b5f2c56a583023aa2e2d4df413e",
    "data/benchmarks/real_brand_outputs.json": "62afe17f3a4f061a7c922cebd770a2345ac90d0bcb9b8a39d5a598e966610d58",
    "data/benchmarks/end_to_end_quality_report.json": "27340cc9ac629dfc7bdaadef5a661e634eb5b08fcf0eba29d1e04145c659be4d",
    "data/benchmarks/brand_visual_reasoning_report.json": "9e2400a1c009d5479e166aabc61dd4bacf6a08d571683acf0de4e006bf99ea50",
}


def canonical_file_sha256(path: Path) -> str:
    # Git may check out text with CRLF on Windows; compare canonical LF bytes.
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def completed_card(reviewer_id: str, base_rating: int) -> dict:
    # Synthetic in-memory fixture used only to test aggregation; never persisted as a review.
    card = _scorecard_template(CASE_IDS)
    card["submission_status"] = "submitted"
    card["reviewer_id"] = reviewer_id
    for case_id, case in card["cases"].items():
        for label, candidate in case["candidates"].items():
            rating = base_rating if label == "A" else 6 - base_rating
            for response in candidate["ratings"].values():
                response.update(rating=rating, reasoning=f"{reviewer_id}: specific output evidence.")
            candidate["strengths"] = "Clear strengths."
            candidate["weaknesses"] = "One limitation."
            candidate["major_design_problems"] = ""
        case["pairwise_preference"] = "A"
        case["pairwise_reasoning"] = "A better supports the stated task."
    for pair in card["contrastive_pairs"].values():
        for response in pair["dimensions"].values():
            response.update(judgment="different", reasoning="The structures differ.")
        for response in pair["fit_by_candidate"].values():
            response.update(judgment=pair["case_ids"][0], reasoning="This candidate better fits the first brief.")
    return card


class HumanEvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        Base.metadata.create_all(cls.engine)
        cls.db = Session(cls.engine)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()
        cls.engine.dispose()

    def test_mapping_is_reproducible_counterbalanced_and_pair_consistent(self):
        first = build_version_mapping(CASE_IDS, 1515)
        second = build_version_mapping(CASE_IDS, 1515)
        self.assertEqual(first, second)
        self.assertEqual(sum(item["A"] == "M12_baseline" for item in first["assignments"].values()), 4)
        self.assertEqual(sum(item["presentation_order"][0] == "A" for item in first["assignments"].values()), 4)
        for left, right in (("case-01", "case-02"), ("case-05", "case-06")):
            self.assertEqual(first["assignments"][left]["A"], first["assignments"][right]["A"])
        self.assertNotEqual(first["assignments"]["case-01"]["A"], first["assignments"]["case-05"]["A"])

    def test_reviewer_packet_is_complete_blind_and_mapping_is_separate(self):
        packet = ROOT / "data/evaluations/m15/reviewer_packet"
        expected = {"README.md", "rubric.md", "scorecard_template.json", *[f"case-{i:02d}.md" for i in range(1, 9)]}
        self.assertEqual({path.name for path in packet.iterdir()}, expected)
        all_text = "\n".join(path.read_text(encoding="utf-8") for path in packet.iterdir())
        for name in ("Linear", "Atlassian", "Jira", "Stripe", "Shopify", "Duolingo", "Coursera", "Airbnb", "Marriott"):
            self.assertIsNone(re.search(rf"\b{re.escape(name)}\b", all_text, flags=re.IGNORECASE))
        for marker in ("Milestone 12", "Milestone 14", "M12_baseline", "M14_improved", "https://"):
            self.assertNotIn(marker.casefold(), all_text.casefold())
        mapping_path = ROOT / "data/evaluations/m15/version_mapping.json"
        self.assertTrue(mapping_path.exists())
        self.assertNotIn("version_mapping.json", {path.name for path in packet.iterdir()})
        for case_id in CASE_IDS:
            content = (packet / f"{case_id}.md").read_text(encoding="utf-8")
            self.assertIn("Anonymous business brief", content)
            self.assertIn("Generated brand profile", content)
            self.assertIn("Generated creative directions", content)
            self.assertIn("Generated website blueprint and design system", content)
            self.assertEqual(content.count("## Candidate "), 2)

    def test_scorecard_validation_accepts_pending_template_and_rejects_bad_ratings(self):
        template = _scorecard_template(CASE_IDS)
        self.assertEqual(validate_scorecard(template), [])
        invalid = completed_card("test-fixture-reviewer", 4)
        invalid["cases"]["case-01"]["candidates"]["A"]["ratings"][CRITERIA[0]]["rating"] = 6
        self.assertTrue(any("integer 1–5" in error for error in validate_scorecard(invalid)))
        invalid = completed_card("test-fixture-reviewer", 4)
        invalid["cases"]["case-01"]["candidates"]["A"]["ratings"][CRITERIA[0]]["rating"] = True
        self.assertTrue(validate_scorecard(invalid))
        invalid = completed_card("test-fixture-reviewer", 4)
        invalid["reviewer_id"] = None
        self.assertTrue(any("reviewer_id" in error for error in validate_scorecard(invalid)))
        invalid = completed_card("test-fixture-reviewer", 4)
        invalid["cases"]["case-01"]["candidates"]["A"]["ratings"][CRITERIA[0]] = ["not", "an", "object"]
        self.assertTrue(validate_scorecard(invalid))

    def test_aggregation_means_medians_preferences_and_agreement(self):
        mapping = build_version_mapping(CASE_IDS, 1515)
        first, second = completed_card("unit-test-alpha", 4), completed_card("unit-test-beta", 4)
        report = aggregate([first, second], mapping)
        self.assertEqual(report["reviewer_count"], 2)
        case_id = "case-02"
        a_system = mapping["assignments"][case_id]["A"]
        cell = report["per_case"][case_id]["by_system"][a_system][CRITERIA[0]]
        self.assertEqual((cell["mean"], cell["median"], cell["n_ratings"]), (4, 4, 2))
        self.assertEqual(cell["agreement"]["exact_agreement_pairs"], 1)
        self.assertEqual(report["pairwise_preference_counts_by_case"][case_id]["counts"]["A"], 2)
        self.assertEqual(report["pairwise_preference_counts_by_case"][case_id]["agreement"]["status"], "unanimous")
        difference = report["per_case"][case_id]["paired_m14_minus_m12"][CRITERIA[0]]["mean_difference"]
        self.assertEqual(difference, -2 if a_system == "M12_baseline" else 2)
        self.assertEqual(len(report["written_feedback"]), 8 * 2 * (2 * len(CRITERIA) + 2 * 2 + 1))
        self.assertEqual(report["status"], "review_submissions_received_descriptive_analysis")

    def test_missing_and_na_are_counted_separately_and_not_as_zero(self):
        mapping = build_version_mapping(CASE_IDS, 1515)
        first, second = completed_card("unit-test-alpha", 4), completed_card("unit-test-beta", 4)
        for card in (first, second):
            response = card["cases"]["case-01"]["candidates"]["A"]["ratings"]["brand_relevance"]
            response.update(rating=None, reasoning="")
        first["cases"]["case-01"]["candidates"]["A"]["ratings"]["brand_relevance"]["rating"] = None
        second["cases"]["case-01"]["candidates"]["A"]["ratings"]["brand_relevance"].update(rating="N/A", reasoning="Not applicable to this output.")
        system = mapping["assignments"]["case-01"]["A"]
        report = aggregate([first, second], mapping)
        cell = report["per_case"]["case-01"]["by_system"][system]["brand_relevance"]
        self.assertEqual((cell["n_ratings"], cell["n_missing"], cell["n_na"], cell["mean"]), (0, 1, 1, None))

    def test_empty_results_do_not_invent_reviewers_or_scores(self):
        mapping = build_version_mapping(CASE_IDS, 1515)
        report = aggregate([], mapping)
        self.assertEqual(report["reviewer_count"], 0)
        self.assertEqual(report["reviewer_ids"], [])
        self.assertEqual(report["written_feedback"], [])
        self.assertEqual(report["status"], "HUMAN EVALUATION PREPARED — REVIEWER PARTICIPATION PENDING")
        self.assertTrue(all(summary["mean"] is None for systems in report["scores_by_criterion_and_system"].values() for summary in systems.values()))

    def test_current_outputs_reproduce_the_committed_m14_report(self):
        m12 = json.loads((ROOT / "data/benchmarks/end_to_end_quality_report.json").read_text(encoding="utf-8"))
        m14 = json.loads((ROOT / "data/benchmarks/brand_visual_reasoning_report.json").read_text(encoding="utf-8"))
        current = evaluate_real_brand_strategies(self.db)
        register = json.loads((ROOT / "data/benchmarks/real_brand_cases.json").read_text(encoding="utf-8"))["cases"]
        self.assertEqual(current["case_count"], 8)
        for item in register:
            _assert_m14_reproduction(current["cases"][item["id"]], m14["cases"][item["id"]], m12["evaluation"]["cases"][item["id"]]["input"])

    def test_m12_and_m14_source_artifacts_remain_unchanged(self):
        for relative, expected_hash in EXPECTED_ARTIFACT_HASHES.items():
            digest = canonical_file_sha256(ROOT / relative)
            self.assertEqual(digest, expected_hash, relative)
        report = json.loads((ROOT / "data/evaluations/m15/evaluation_report.json").read_text(encoding="utf-8"))
        self.assertEqual(report["reviewer_count"], 0)
        self.assertEqual(report["reviewer_ids"], [])


if __name__ == "__main__":
    unittest.main()
