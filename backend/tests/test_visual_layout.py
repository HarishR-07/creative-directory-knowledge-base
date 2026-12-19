import unittest

from app.visual_intelligence.contracts import VisualRequest, parse_payload
from app.visual_intelligence.layout import layout_at, layout_system
from visual_fixtures import database, approve, layout, typed


class LayoutTests(unittest.TestCase):
    def setUp(self):
        self.engine, self.db, self.source = database()
        self.request = VisualRequest(context={"purpose": "editorial"},
            capabilities={"supported": ["grid-layout", "responsive-layout", "collapsible-navigation"]})

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_breakpoints_and_order(self):
        item = parse_payload(layout())
        self.assertEqual([layout_at(item, n).columns for n in (0, 767, 768, 1440)], [1, 1, 2, 2])
        data = layout()
        data["attributes"]["steps"][1]["reading_order"].reverse()
        with self.assertRaises(ValueError):
            parse_payload(data)

    def test_invalid_spans_and_slots(self):
        data = layout()
        data["attributes"]["steps"][0]["placements"][0]["span"] = 2
        with self.assertRaises(ValueError):
            parse_payload(data)
        data = layout()
        data["attributes"]["steps"][0]["reading_order"] = ["intro"]
        with self.assertRaises(ValueError):
            parse_payload(data)

    def test_capability_and_empty(self):
        self.assertEqual(layout_system(self.db, self.request).decision.status, "insufficient_approved_knowledge")
        approve(self.db, self.source, layout())
        result = layout_system(self.db, self.request)
        self.assertEqual(result.decision.status, "recommended")
        self.assertEqual(result.model_dump_json(), layout_system(self.db, self.request).model_dump_json())
        self.request.capabilities.supported.remove("grid-layout")
        self.assertEqual(layout_system(self.db, self.request).decision.status, "capability_limited")

    def test_spacing_and_hierarchy(self):
        spacing = typed("spacing_system", "spacing", {"tokens": [{"name": "small", "px": 8},
            {"name": "large", "px": 24}], "content_measure_ch": 65})
        row = approve(self.db, self.source, spacing)
        data = layout()
        data["attributes"]["spacing_id"] = row.id
        approve(self.db, self.source, data)
        spacing["attributes"]["tokens"].reverse()
        with self.assertRaises(ValueError):
            parse_payload(spacing)
        hierarchy = typed("visual_hierarchy", "hierarchy", {"priority": ["title", "action"],
            "primary_action": "missing", "guidance": ["Synthetic"]})
        with self.assertRaises(ValueError):
            parse_payload(hierarchy)

    def test_composition_and_references(self):
        composition = typed("composition", "composition", {"alignment": "start", "balance": "asymmetrical",
            "grouping": ["related"], "focal_priority": ["title"], "rhythm": "regular", "guidance": ["Group"]})
        row = approve(self.db, self.source, composition)
        data = layout()
        data["attributes"]["composition_id"] = row.id
        approve(self.db, self.source, data)
        from app.review_service import apply_review, ReviewError
        from app.schemas import ReviewDecision
        with self.assertRaises(ReviewError):
            apply_review(self.db, "design", row, ReviewDecision(status="archived", note="Archive fixture"), "reviewer")
