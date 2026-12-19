import unittest

from app.visual_intelligence.colour import colour_system, contrast_checks, hsl
from app.visual_intelligence.contracts import VisualRequest, parse_payload
from visual_fixtures import database, approve, palette, typed


class ColourTests(unittest.TestCase):
    def setUp(self):
        self.engine, self.db, self.source = database()
        self.request = VisualRequest(context={"purpose": "editorial", "business_category": "education"})

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_hsl_and_contrast(self):
        self.assertEqual(hsl("#FF0000"), {"hue": 0, "saturation": 1, "lightness": .5})
        checks = contrast_checks(parse_payload(palette()))
        self.assertEqual(len(checks), 4)
        self.assertTrue(all(c["passes"] for c in checks))
        self.assertAlmostEqual(contrast_checks(parse_payload(palette()))[0]["ratio"], 18.883, places=2)

    def test_invalid_roles_and_states(self):
        data = palette()
        data["attributes"]["themes"][0]["roles"]["text"] = "missing"
        with self.assertRaises(ValueError):
            parse_payload(data)
        data = palette()
        data["attributes"]["themes"][0]["pairs"][0]["state"] = "focus"
        with self.assertRaises(ValueError):
            parse_payload(data)

    def test_failed_contrast_blocks_selection(self):
        data = palette()
        data["attributes"]["swatches"][0]["value"] = "#EEEEEE"
        approve(self.db, self.source, data)
        result = colour_system(self.db, self.request)
        self.assertEqual(result.decision.status, "policy_restricted")
        self.assertIn("contrast", " ".join(result.decision.reasons))

    def test_approved_theme_and_determinism(self):
        self.assertEqual(colour_system(self.db, self.request).decision.status, "insufficient_approved_knowledge")
        approve(self.db, self.source, palette())
        a = colour_system(self.db, self.request)
        self.assertEqual(a.decision.status, "recommended")
        self.assertEqual(len(a.contrast), 4)
        self.assertEqual(a.model_dump_json(), colour_system(self.db, self.request).model_dump_json())
        self.assertIn("swatches", a.model_dump()["decision"]["selected"]["payload"]["attributes"])

    def test_theory_and_semantic_reference(self):
        theory = typed("colour", "theory", {"relationship": "analogous", "emphasis": "low",
            "temperature": "warm", "guidance": ["Synthetic guidance"]})
        approve(self.db, self.source, theory)
        row = approve(self.db, self.source, palette())
        semantics = typed("colour_semantics", "semantics", {"palette_id": row.id,
            "role_guidance": {"text": ["Use for body text"]}})
        approve(self.db, self.source, semantics)
        semantics["attributes"]["palette_id"] = "00000000-0000-0000-0000-000000000000"
        with self.assertRaises(ValueError):
            approve(self.db, self.source, semantics)

    def test_relationship_mismatch(self):
        data = palette()
        data["attributes"]["relationship"] = "triadic"
        data["attributes"]["themes"][0]["roles"].update(primary="ink", secondary="paper", accent="ink")
        from app.visual_intelligence.colour import relationship_checks
        self.assertEqual(relationship_checks(parse_payload(data))[0]["state"], "unknown")
