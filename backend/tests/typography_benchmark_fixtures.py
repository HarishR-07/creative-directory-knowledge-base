"""Isolated synthetic benchmark catalogue. Never connects to the application database."""
from datetime import datetime
from pathlib import Path
import json
from uuid import NAMESPACE_URL, uuid5

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db import Base
from app.models import AuditLog, Source
from app.review_service import apply_review
from app.schemas import ReviewDecision
from app.typography_catalogue import create_typography_record


def ident(name):
    return str(uuid5(NAMESPACE_URL, "synthetic-m18-benchmark/" + name))


def synthetic_catalogue():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    db = Session(engine)
    source = Source(id=ident("source"), name="Synthetic benchmark only", url="https://example.org/typography")
    db.add(source)
    db.commit()
    examples = json.loads((Path(__file__).resolve().parents[2] / "docs/milestones/M17_STAGE_B_EXAMPLES.json").read_text())
    def example(kind):
        p = json.loads(json.dumps(next(p for p in examples if p["kind"] == kind)))
        p["provenance"]["basis"] = "editorial_judgment"
        p["provenance"]["claims"][0]["basis"] = "editorial_judgment"
        return p
    approval = ReviewDecision(status="approved", note="Synthetic fixture review",
        source_inspected=True, claim_supported=True, classification_appropriate=True, limitations_accurate=True)
    def create(name, payload):
        row = create_typography_record(db, title=name, payload=payload, source_id=source.id,
                                       actor="synthetic-fixture", record_id=ident(name))
        apply_review(db, "design", row, approval, "synthetic-reviewer")
        # Stabilize audit identity and time only inside this disposable fixture.
        audit = db.scalar(select(AuditLog).where(AuditLog.entity_id == row.id,
            AuditLog.action == "design_intelligence_record.reviewed"))
        audit.id = ident("review/" + name)
        audit.created_at = datetime(2026, 1, 1, 12)
        db.commit()
        return row
    for code in ("example-serif", "example-sans", "example-mono"):
        p = example("classification")
        p.update(code=code, label=code)
        create(code, p)
    for name, code, usage in (
        ("Fixture Editorial", "example-serif", ["display", "body-text", "editorial", "healthcare", "education", "hospitality"]),
        ("Fixture Interface", "example-sans", ["display", "body-text", "interface", "saas", "finance", "ecommerce"]),
        ("Fixture Technical", "example-mono", ["display", "body-text", "code", "technology", "creative-studio"]),
    ):
        p = example("font_family")
        p.update(canonical_name=name, classifications=[code], intended_usage=usage)
        p["provenance"]["sources"][0].update(source_kind="official_documentation", checked_on="2026-01-01")
        p["provenance"]["sources"].append({"key": "license", "url": "https://example.org/license",
            "locator": "Synthetic terms", "source_kind": "official_license", "checked_on": "2026-01-01"})
        p["provenance"]["claims"][0]["field_path"] = "canonical_name"
        p["provenance"]["claims"].extend([
            {"field_path": "assets.0", "basis": "official_documentation", "source_keys": ["example"]},
            {"field_path": "intended_usage", "basis": "editorial_judgment"},
            {"field_path": "classifications", "basis": "editorial_judgment"}])
        p["assets"][0]["coverage"] = [{"script": "Latn", "languages": ["en"],
            "coverage": "documented", "source_keys": ["example"]}]
        p["assets"][0]["licensing"] = {"name": "Synthetic terms", "license_url": "https://example.org/license",
            **{k: {"state": "verified_permitted", "source_keys": ["license"]}
               for k in ("website", "commercial_website", "self_hosting", "redistribution", "modification")},
            "attribution": {"state": "not_required", "source_keys": ["license"]}}
        create(name, p)
    return engine, db
