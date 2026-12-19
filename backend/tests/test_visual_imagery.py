import unittest

from app.visual_intelligence.contracts import Domain, VisualRequest, parse_payload
from app.visual_intelligence.imagery import art_direction, asset_observations
from app.visual_intelligence.service import recommend
from visual_fixtures import database, approve, typed


def image_data():
    return typed("imagery", "image", {"category": "photography", "subject": "Synthetic product",
        "decorative": False, "description_intent": "Describe the product",
        "crops": [{"min_width": 0, "aspect_width": 1, "aspect_height": 1,
            "region": {"x": 0, "y": 0, "width": 1, "height": 1},
            "focal": {"x": .2, "y": .2, "width": .4, "height": .4}}]})


class ImageryTests(unittest.TestCase):
    def setUp(self):
        self.engine, self.db, self.source = database()
        self.request = VisualRequest(context={"purpose": "editorial"})

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_crop_bounds(self):
        data = image_data()
        data["attributes"]["crops"][0]["focal"]["x"] = .9
        with self.assertRaises(ValueError):
            parse_payload(data)

    def test_direction_without_asset(self):
        image = parse_payload(image_data())
        self.assertEqual(asset_observations(image)[0].state, "unknown")
        approve(self.db, self.source, image_data())
        self.assertEqual(recommend(self.db, Domain.IMAGERY, self.request, kind="image").status, "recommended")

    def test_reference_only_and_unknown_rights(self):
        data = image_data()
        data["attributes"]["asset"] = {"reference": "https://example.org/image", "classification": "reference-only"}
        approve(self.db, self.source, data)
        self.assertEqual(recommend(self.db, Domain.IMAGERY, self.request).status, "policy_restricted")

    def test_licensed_asset_needs_citation_and_capability(self):
        data = image_data()
        data["attributes"]["asset"] = {"reference": "https://example.org/image", "classification": "licensed",
            "attribution": "not-required", "width_px": 1000, "height_px": 1000, "bytes": 500}
        data["rights"] = {"state": "verified_permitted", "permissions": ["commercial"], "source_keys": ["license"]}
        with self.assertRaises(ValueError):
            parse_payload(data)
        data["provenance"]["sources"].append({"key": "license", "url": "https://example.org/license",
            "locator": "Synthetic terms", "source_kind": "official_license", "checked_on": "2026-01-01"})
        approve(self.db, self.source, data)
        self.assertEqual(recommend(self.db, Domain.IMAGERY, self.request).status, "policy_restricted")
        self.request.required_permissions = ["commercial"]
        self.assertEqual(recommend(self.db, Domain.IMAGERY, self.request).status, "capability_limited")
        self.request.capabilities.supported = ["image-assets"]
        self.assertEqual(recommend(self.db, Domain.IMAGERY, self.request).status, "recommended")
        self.request.required_permissions = ["redistribution"]
        self.assertEqual(recommend(self.db, Domain.IMAGERY, self.request).status, "policy_restricted")

    def test_art_direction_and_determinism(self):
        data = typed("art_direction", "art-direction", {"categories": ["illustration"], "lighting": "soft",
            "perspective": "eye-level", "depth": "flat", "colour_treatment": "Restrained",
            "background": "Plain", "sequencing": ["Introduce context before detail"]})
        self.assertEqual(art_direction(self.db, self.request).decision.status, "insufficient_approved_knowledge")
        approve(self.db, self.source, data)
        self.assertEqual(art_direction(self.db, self.request).model_dump_json(),
                         art_direction(self.db, self.request).model_dump_json())

    def test_image_composition(self):
        crop = image_data()["attributes"]["crops"]
        data = typed("image_composition", "image-composition", {"framing": "wide",
            "subject_placement": "left", "negative_space": "right", "crops": crop})
        self.assertEqual(parse_payload(data).attributes.framing, "wide")
