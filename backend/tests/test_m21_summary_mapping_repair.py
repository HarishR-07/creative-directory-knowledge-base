import unittest
from copy import deepcopy

from scripts.repair_m21_summary_mappings import narrow_summary


class SummaryMappingRepairTests(unittest.TestCase):
    def setUp(self):
        self.metadata = {"knowledge_evidence": {"item": {"provenance": {
            "sources": [
                {"key": "standard", "url": "https://www.w3.org/TR/WCAG22/#reflow",
                 "source_kind": "official_specification"},
                {"key": "guidance", "source_kind": "official_documentation"}],
            "claims": [
                {"path": "summary", "basis": "verified_fact", "source_keys": ["standard", "guidance"]},
                {"path": "attributes.title", "basis": "contextual_judgment", "source_keys": []}]},
            "rights": {"state": "unknown"}}}}

    def test_narrows_only_summary_and_is_idempotent(self):
        expected = deepcopy(self.metadata)
        expected["knowledge_evidence"]["item"]["provenance"]["claims"][0]["source_keys"] = ["standard"]
        self.assertTrue(narrow_summary(self.metadata, "item", "reflow"))
        self.assertEqual(self.metadata, expected)
        self.assertFalse(narrow_summary(self.metadata, "item", "reflow"))

    def test_rejects_unexpected_source_and_basis(self):
        with self.assertRaises(ValueError):
            narrow_summary(self.metadata, "item", "resize-text")
        self.metadata["knowledge_evidence"]["item"]["provenance"]["claims"][0]["basis"] = "contextual_judgment"
        with self.assertRaises(ValueError):
            narrow_summary(self.metadata, "item", "reflow")
