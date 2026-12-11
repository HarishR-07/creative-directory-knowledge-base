import unittest

from scripts.audit_curated_corpus import build_report


class CuratedCorpusTests(unittest.TestCase):
    def test_corpus_seed_is_sourced_unique_traceable_and_pending(self):
        report = build_report()
        self.assertTrue(all(report["validation"]["checks"].values()))
        self.assertEqual(report["fixture_inventory"]["seed_records"], 41)
        self.assertEqual(report["fixture_inventory"]["source_linked_curated_records"], 31)
        self.assertEqual(report["fixture_inventory"]["unlinked_research_placeholders"], 10)
        self.assertEqual(report["fixture_inventory"]["approved"], 0)
        self.assertEqual(report["fixture_inventory"]["rejected"], 0)
        self.assertEqual(report["fixture_inventory"]["source_pages_inspected_referenced"], 14)
        self.assertEqual(report["evidence_traceability_checks"]["checks_passed"], 4)
        self.assertEqual(report["synthetic_retrieval_evaluation"]["passed_cases"], 10)


if __name__ == "__main__":
    unittest.main()
