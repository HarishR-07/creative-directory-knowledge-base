import unittest

from app.visual_intelligence.context import contextual_score, normalize
from app.visual_intelligence.contracts import ScorePart


class FoundationTests(unittest.TestCase):
    def test_controlled_aliases_do_not_fuzzy_match(self):
        self.assertEqual(normalize("B2B SaaS"), "saas")
        self.assertEqual(normalize("Architecture and Interior Design"), "architecture")
        self.assertNotEqual(normalize("architecture software"), "architecture")

    def test_dimension_contribution_is_bounded(self):
        parts = [ScorePart(dimension="audiences", matched=["a", "b"], unknown=False),
                 ScorePart(dimension="purposes", matched=["discovery"], unknown=False)]
        self.assertEqual(contextual_score(parts, {"audiences": {"a", "b", "c", "d"},
                                                 "purposes": {"discovery"}}), 7.5)
