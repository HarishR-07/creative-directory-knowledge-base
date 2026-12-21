import unittest
from copy import deepcopy

from scripts.narrow_m21_normative_details import REVISIONS, revise


class NormativeDetailTests(unittest.TestCase):
    def test_scoped_revisions_preserve_other_metadata_and_are_idempotent(self):
        for item_id, (anchor, old, new) in REVISIONS.items():
            with self.subTest(item_id=item_id):
                metadata = {"knowledge_evidence": {item_id: {
                    "provenance": {
                        "sources": [{"key": "standard", "url": "https://www.w3.org/TR/WCAG22/#" + anchor}],
                        "claims": [{"path": "attributes.details", "basis": "verified_fact",
                                    "source_keys": ["standard", "guidance"]}]},
                    "rights": {"state": "unknown"}}}}
                expected = deepcopy(metadata)
                expected["knowledge_evidence"][item_id]["provenance"]["claims"][0]["source_keys"] = ["standard"]
                details, changed = revise(item_id, old, metadata)
                self.assertEqual((details, changed), (new, True))
                self.assertEqual(metadata, expected)
                self.assertEqual(revise(item_id, new, metadata), (new, False))
                with self.assertRaises(ValueError):
                    revise(item_id, "Unrecognized user edit", metadata)

    def test_rejects_unexpected_source(self):
        item_id = next(iter(REVISIONS))
        metadata = {"knowledge_evidence": {item_id: {"provenance": {
            "sources": [{"key": "standard", "url": "https://example.org/"}], "claims": []}}}}
        with self.assertRaises(ValueError):
            revise(item_id, REVISIONS[item_id][1], metadata)
