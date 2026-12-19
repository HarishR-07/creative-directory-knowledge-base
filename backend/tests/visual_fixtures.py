"""Disposable, explicitly synthetic visual fixtures."""
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db import Base
from app.models import Source
from app.schemas import ReviewDecision
from app.review_service import apply_review
from app.visual_intelligence.catalogue import create_proposal


def database():
    engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    db = Session(engine)
    source = Source(name="Synthetic visual fixture", url="https://example.org/visual")
    db.add(source)
    db.commit()
    return engine, db, source


def principle(domain="colour", name="Synthetic principle"):
    return {"schema_version": "visual_knowledge.v1", "domain": domain, "kind": "principle",
        "name": name, "summary": "Synthetic test guidance", "intended_use": ["editorial"],
        "suitability": {"purposes": ["editorial"], "categories": ["education"]},
        "provenance": {"sources": [{"key": "source", "url": "https://example.org/visual",
            "locator": "Fixture section", "source_kind": "professional_observation"}],
            "claims": [{"path": "attributes.rules.0", "basis": "contextual_judgment"}],
            "limitations": ["Synthetic fixture only"]},
        "attributes": {"technique": "grouping", "rules": ["Group related content"]}}


def approve(db, source, data):
    row = create_proposal(db, data, source.id, "fixture-author")
    apply_review(db, "design", row, ReviewDecision(status="approved", note="Synthetic review only",
        source_inspected=True, claim_supported=True, classification_appropriate=True,
        limitations_accurate=True), "fixture-reviewer")
    return row


def typed(domain, kind, attributes, name=None):
    data = principle(domain, name or "Synthetic " + domain)
    data.update(kind=kind, attributes=attributes)
    data["provenance"]["claims"][0]["path"] = "attributes"
    return data


def palette(name="Synthetic palette"):
    roles = {r: "ink" for r in ("primary", "secondary", "accent", "neutral", "text", "border",
                                 "success", "warning", "error", "informational")}
    roles.update(background="paper", surface="paper")
    pairs = [{"foreground": "text", "background": bg, "use": "normal_text"}
             for bg in ("background", "surface")]
    return typed("colour_palette", "palette", {
        "swatches": [{"id": "ink", "value": "#111111"}, {"id": "paper", "value": "#FFFFFF"}],
        "relationship": "achromatic", "themes": [{"mode": "light", "roles": roles, "pairs": pairs},
        {"mode": "dark", "roles": {**roles, "text": "paper", "background": "ink", "surface": "ink"},
         "pairs": pairs}], "usage": ["Synthetic theme"]}, name)


def layout(name="Synthetic layout"):
    slots = ["intro", "details"]
    return typed("layout", "layout", {"family": "content-first", "slots": slots,
        "steps": [{"min_width": width, "columns": columns, "gap_px": gap,
            "navigation": "collapsed" if columns == 1 else "expanded",
            "image_placement": "none", "reading_order": list(slots),
            "placements": [{"slot": slot, "span": 1} for slot in slots]}
            for width, columns, gap in ((0, 1, 16), (768, 2, 24), (1200, 2, 32))],
        "guidance": ["Synthetic content-first arrangement"]}, name)
