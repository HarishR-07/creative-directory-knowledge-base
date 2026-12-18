import copy
import json
import unittest
from pathlib import Path

from pydantic import ValidationError

from app.typography_schemas import (
    TYPOGRAPHY_ADAPTER, canonical_family_name, parse_record_data, record_data_projection,
)

EXAMPLES = Path(__file__).resolve().parents[2] / "docs/milestones/M17_STAGE_B_EXAMPLES.json"


class TypographySchemaTests(unittest.TestCase):
    def setUp(self):
        self.examples = json.loads(EXAMPLES.read_text(encoding="utf-8"))

    def validate(self, value):
        return TYPOGRAPHY_ADAPTER.validate_json(json.dumps(value))

    def example(self, kind):
        return copy.deepcopy(next(row for row in self.examples if row["kind"] == kind))

    def test_examples_and_envelope_roundtrip(self):
        self.assertEqual(len(self.examples), 5)
        for row in self.examples:
            with self.subTest(kind=row["kind"]):
                payload = self.validate(row)
                self.assertEqual(parse_record_data(record_data_projection(payload)), payload)
        projected = record_data_projection(self.validate(self.example("role")))
        projected["source_locator"] = "Changed"
        with self.assertRaises(ValueError):
            parse_record_data(projected)

    def test_family_identity_assets_and_preview(self):
        self.assertEqual(canonical_family_name("  Ｅxample   Family "), "example family")
        for change in ("alias", "weight", "axis", "preview", "source", "coverage"):
            row = self.example("font_family")
            asset = row["assets"][0]
            if change == "alias":
                row["aliases"] = ["EXAMPLE FAMILY"]
            elif change == "weight":
                asset["weights"] = [900]
            elif change == "axis":
                asset["axes"][0]["default"] = 800
            elif change == "preview":
                row["preview"].update(mode="asset_reference", asset_key="example-variable", weight=800, style="normal")
            elif change == "source":
                asset["source_keys"] = ["missing"]
            else:
                asset["coverage"][0]["coverage"] = "documented"
            with self.subTest(change=change), self.assertRaises(ValidationError):
                self.validate(row)

    def test_license_permissions_need_dated_authoritative_source(self):
        row = self.example("font_family")
        row["licensing"] = {"name": "Example license", "license_url": "https://example.org/license",
                            "website": {"state": "verified_permitted", "source_keys": ["example"]}}
        with self.assertRaises(ValidationError):
            self.validate(row)
        row["provenance"]["sources"].append({"key": "license", "url": "https://example.org/license",
            "locator": "Terms", "source_kind": "official_license", "checked_on": "2026-12-18"})
        row["licensing"]["website"]["source_keys"] = ["license"]
        self.validate(row)
        row["licensing"]["website"]["state"] = "verified_restricted"
        with self.assertRaises(ValidationError):
            self.validate(row)

    def test_pairing_and_scale_constraints(self):
        pairing = self.example("pairing")
        pairing["secondary"]["family_id"] = pairing["primary"]["family_id"]
        with self.assertRaises(ValidationError):
            self.validate(pairing)
        system = self.example("system")
        system["roles"][0]["size"]["max_viewport_px"] = 300
        with self.assertRaises(ValidationError):
            self.validate(system)
        system = self.example("system")
        system["scale"] = "modular"
        with self.assertRaises(ValidationError):
            self.validate(system)
        system["ratio"] = 1.25
        with self.assertRaises(ValidationError):
            self.validate(system)
        system["roles"][0]["size"] = {"min_px": 31.25, "max_px": 31.25}
        self.validate(system)

    def test_unknown_fields_versions_and_claim_paths(self):
        for field, value in (("schema_version", "typography.v2"), ("unexpected", True)):
            row = self.example("role")
            row[field] = value
            with self.assertRaises(ValidationError):
                self.validate(row)
        row = self.example("role")
        row["provenance"]["claims"][0]["field_path"] = "missing.field"
        with self.assertRaises(ValidationError):
            self.validate(row)
