import json
import unittest
from pathlib import Path

from sqlalchemy.orm import Session

import test_typography_engine as engine_fixtures
from app.typography_intelligence.benchmark import BenchmarkDataset, run_benchmark
from app.typography_intelligence.preview import PreviewRequest, ViewportProfile, preview
from typography_benchmark_fixtures import synthetic_catalogue


class TypographyPreviewTests(unittest.TestCase):
    setUp = engine_fixtures.EngineTypographyTests.setUp
    tearDown = engine_fixtures.EngineTypographyTests.tearDown
    payload = engine_fixtures.EngineTypographyTests.payload
    create = engine_fixtures.EngineTypographyTests.create
    setup_classes = engine_fixtures.EngineTypographyTests.setup_classes
    family = engine_fixtures.EngineTypographyTests.family
    setup_families = engine_fixtures.EngineTypographyTests.setup_families
    payload_request = engine_fixtures.EngineTypographyTests.payload_request

    def test_empty_preview_is_illustrative(self):
        result = preview(self.db, PreviewRequest(engine=self.payload_request()))
        self.assertEqual(result.mode, "illustrative_generic")
        self.assertEqual(result.font_rendering, "generic_fallback")
        self.assertTrue(result.illustrative_points)
        self.assertFalse(result.unrendered_assets)
        self.assertTrue(all(c.state == "unknown" for d in result.assessment.dimensions
                            if d.name != "engine" for c in d.checks))

    def test_approved_preview_labels_unrendered_assets_and_checks_profiles(self):
        self.setup_families()
        request = PreviewRequest(engine=self.payload_request())
        result = preview(self.db, request)
        self.assertEqual(result.mode, "system_generic_fallback")
        self.assertTrue(result.unrendered_assets)
        self.assertEqual(len(result.assessment.viewports), 3)
        self.assertEqual(len(result.assessment.dimensions), 6)
        self.assertFalse(any(c.state == "fail" for d in result.assessment.dimensions for c in d.checks))
        self.assertTrue(any(c.state == "unknown" for d in result.assessment.dimensions for c in d.checks))
        self.assertEqual(result.model_dump_json(), preview(self.db, request).model_dump_json())

    def test_invalid_profiles_and_versions(self):
        with self.assertRaises(ValueError):
            ViewportProfile(name="tiny", width=100, height=800)
        profile = ViewportProfile(name="duplicate", width=390, height=844)
        with self.assertRaises(ValueError):
            PreviewRequest(engine=self.payload_request(), profiles=[profile, profile])
        with self.assertRaises(ValueError):
            PreviewRequest.model_validate({"engine": self.payload_request().model_dump(), "extra": True})

    def test_preview_endpoint_requires_auth_and_validates(self):
        from fastapi.testclient import TestClient
        from app.main import app
        from app.auth import require_admin
        from app.db import get_db
        client = TestClient(app)
        payload = PreviewRequest(engine=self.payload_request()).model_dump(mode="json")
        path = "/api/v1/creative/typography/preview"
        self.assertEqual(client.post(path, json=payload).status_code, 401)
        app.dependency_overrides[require_admin] = lambda: "test-admin"
        def test_db():
            with Session(self.engine) as db:
                yield db
        app.dependency_overrides[get_db] = test_db
        try:
            self.assertEqual(client.post(path, json=payload).json()["mode"], "illustrative_generic")
            self.assertEqual(client.post(path, json={**payload, "profiles": []}).status_code, 422)
        finally:
            app.dependency_overrides.pop(require_admin, None)
            app.dependency_overrides.pop(get_db, None)

    def test_benchmark_reproducibility(self):
        path = Path(__file__).parent / "fixtures" / "typography_benchmark.v1.json"
        dataset = BenchmarkDataset.model_validate_json(path.read_text(encoding="utf-8"))
        empty = run_benchmark(self.db, dataset, "empty")
        self.assertEqual(empty["overall"], "pass")
        self.assertEqual(len(empty["cases"]), 12)
        self.assertEqual(empty["diversity"]["state"], "unknown")
        reports = []
        for _ in range(2):
            engine, db = synthetic_catalogue()
            try:
                reports.append(run_benchmark(db, dataset, "synthetic"))
            finally:
                db.close()
                engine.dispose()
        self.assertEqual(json.dumps(reports[0], sort_keys=True), json.dumps(reports[1], sort_keys=True))
        self.assertEqual(reports[0]["overall"], "pass")
        self.assertGreater(reports[0]["diversity"]["distinct_directions"], 1)

    def test_duplicate_benchmark_ids_rejected(self):
        path = Path(__file__).parent / "fixtures" / "typography_benchmark.v1.json"
        dataset = BenchmarkDataset.model_validate_json(path.read_text(encoding="utf-8"))
        dataset.cases.append(dataset.cases[0])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            run_benchmark(self.db, dataset, "empty")
