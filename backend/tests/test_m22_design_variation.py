import unittest

from app.creative_engine.design_system import _accent_from_brand


class M22DesignVariationTests(unittest.TestCase):
    def _brand(self, personality):
        return type("Brand", (), {
            "existing_visual_identity": type("Identity", (), {"colors": []})(),
            "brand_personality": personality,
            "preferences": [],
            "market_positioning": None,
            "industry": None,
            "business_description": "A small organization",
        })()

    def test_explicit_style_cues_create_distinct_provisional_accents(self):
        results = [
            _accent_from_brand(self._brand(["calm", "trustworthy"])),
            _accent_from_brand(self._brand(["community-minded", "inclusive"])),
            _accent_from_brand(self._brand(["material", "measured"])),
            _accent_from_brand(self._brand(["warm", "personal"])),
        ]
        self.assertEqual(len({item[0] for item in results}), 4)
        for color, _rationale, origin, attributes, _limitations in results:
            self.assertEqual(origin, "system_inference")
            self.assertEqual(attributes, ["brand.brand_personality"])
            self.assertTrue(color.startswith("#"))

    def test_no_style_cue_keeps_default_provisional(self):
        _color, rationale, origin, attributes, _limitations = _accent_from_brand(self._brand(["clear", "modern"]))
        self.assertEqual(origin, "provisional")
        self.assertEqual(attributes, [])
        self.assertIn("provisional", rationale.casefold())
