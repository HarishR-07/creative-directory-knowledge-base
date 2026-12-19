"""Seed a disposable, synthetic catalogue for Stage H2 browser tests only."""

from pathlib import Path
import sys

from sqlalchemy import select

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
TESTS = BACKEND / "tests"
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(TESTS))

from app.db import SessionLocal  # noqa: E402
from app.models import AuditLog, DesignIntelligenceRecord, KnowledgeItem, Source  # noqa: E402
from app.review_service import apply_review  # noqa: E402
from app.schemas import ReviewDecision  # noqa: E402
from app.typography_catalogue import create_typography_record  # noqa: E402
from app.visual_intelligence.catalogue import create_proposal  # noqa: E402
from test_m20_interaction import interaction_data  # noqa: E402
from test_m20_motion import motion_data  # noqa: E402
from test_m20_spatial import spatial_data  # noqa: E402
from test_visual_components import component_data, interaction_data as visual_interaction_data  # noqa: E402
from typography_benchmark_fixtures import synthetic_catalogue  # noqa: E402
from visual_fixtures import approve, layout, palette, typed  # noqa: E402


APPROVAL_TITLE = "Stage H2 synthetic approval record"
REJECTION_TITLE = "Stage H2 synthetic rejection record"


def copy_typography_fixture(db):
    fixture_engine, fixture_db = synthetic_catalogue()
    try:
        for model in (Source, DesignIntelligenceRecord, AuditLog):
            for row in fixture_db.scalars(select(model)):
                values = {column.name: getattr(row, column.name) for column in model.__table__.columns}
                db.add(model(**values))
        db.commit()
    finally:
        fixture_db.close()
        fixture_engine.dispose()


def add_visual_and_m20_fixtures(db, source):
    def make_suitable(data):
        data["suitability"] = {"categories": ["saas"], "purposes": ["product"]}
        return data

    colour = make_suitable(palette("Stage H2 synthetic palette"))
    colour_record = approve(db, source, colour)
    layout_data = make_suitable(layout("Stage H2 synthetic layout"))
    layout_record = approve(db, source, layout_data)

    art = typed("art_direction", "art-direction", {
        "categories": ["illustration"], "lighting": "soft", "perspective": "eye-level",
        "depth": "flat", "colour_treatment": "Synthetic restrained palette", "background": "Plain",
        "sequencing": ["Context before detail"], "palette_id": colour_record.id,
        "layout_id": layout_record.id,
    }, "Stage H2 synthetic art direction")
    make_suitable(art)
    approve(db, source, art)

    visual_interaction = visual_interaction_data()
    make_suitable(visual_interaction)
    visual_interaction_record = approve(db, source, visual_interaction)
    component = component_data(interaction_id=visual_interaction_record.id)
    make_suitable(component)
    approve(db, source, component)

    motion = motion_data()
    motion["suitability"].update(categories=["saas"], purposes=["product"])
    approve(db, source, motion)

    interaction = interaction_data()
    interaction["suitability"].update(categories=["saas"], purposes=["product"])
    approve(db, source, interaction)

    spatial = spatial_data(use_case="data_explanation", category="saas")
    spatial["suitability"].update(categories=["saas"], purposes=["product"])
    approve(db, source, spatial)


def add_review_records(db, source):
    for title in (APPROVAL_TITLE, REJECTION_TITLE):
        db.add(KnowledgeItem(
            title=title,
            normalized_title=title.casefold(),
            knowledge_type="manual_note",
            category="stage-h2-browser-test",
            summary="Synthetic disposable record created only for Stage H2 browser verification.",
            details="This test record contains no user data and is deleted with the CI SQLite database.",
            evidence_classification="research_finding",
            source_locator="Synthetic fixture, section 1",
            review_status="pending_review",
            source_id=source.id,
        ))
    db.commit()


def main():
    db = SessionLocal()
    try:
        source = Source(name="Stage H2 synthetic browser source", url="https://example.org/visual",
                        source_type="documentation", usage_notes="Synthetic CI fixture only")
        db.add(source)
        db.commit()
        copy_typography_fixture(db)
        add_visual_and_m20_fixtures(db, source)
        add_review_records(db, source)
        print("Seeded disposable Stage H2 synthetic records.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
