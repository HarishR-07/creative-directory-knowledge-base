import json
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.auth import require_admin
from app.db import Base, get_db
from app.main import app
from app.typography_transfer import CatalogueTransfer, import_catalogue

SEED = Path(__file__).resolve().parents[2] / "data/seeds/typography_catalogue.v1.json"


class TypographyApiTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        self.seed = json.loads(SEED.read_text(encoding="utf-8"))
        import_catalogue(self.db, CatalogueTransfer.model_validate(self.seed), "researcher")
        app.dependency_overrides[get_db] = lambda: self.db
        self.client = TestClient(app)

    def tearDown(self):
        app.dependency_overrides.clear()
        self.client.close()
        self.db.close()
        self.engine.dispose()

    def test_requires_admin(self):
        for path in ("/api/v1/typography", "/api/v1/typography/export", "/api/v1/typography/import"):
            response = self.client.post(path, json=self.seed) if path.endswith("import") else self.client.get(path)
            self.assertEqual(response.status_code, 401)

    def test_filters_details_and_transfer(self):
        app.dependency_overrides[require_admin] = lambda: "reviewer"
        path = "/api/v1/typography"
        response = self.client.get(path, params={"kind": "font_family", "script": "Taml", "variable": "true"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["total"], 2)
        item = response.json()["items"][0]
        detail = self.client.get(path + "/" + item["id"]).json()
        self.assertEqual(detail["payload"]["kind"], "font_family")
        self.assertEqual(self.client.get(path, params={"permission": "website"}).json()["total"], 9)
        self.assertEqual(self.client.get(path, params={"asset_script": "Taml", "variable": "true"}).json()["total"], 0)
        self.assertEqual(self.client.get(path, params={"kind": "pairing", "role": "body"}).json()["total"], 3)
        self.assertEqual(self.client.get(path, params={"q": "Playfair", "page_size": 1}).json()["total"], 1)
        exported = self.client.get(path + "/export").json()
        self.assertEqual(len(exported["records"]), 30)
        self.assertEqual(len(self.client.post(path + "/import", json=exported).json()["unchanged"]), 30)
        self.assertEqual(self.client.get(path + "/missing").status_code, 404)
        self.assertEqual(self.client.get(path, params={"kind": "invalid"}).status_code, 422)
