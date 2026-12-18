import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.dashboard import dashboard_catalogue, dashboard_jobs, dashboard_overview, dashboard_recent_audit, review_motion_record
from app.db import Base
from app.models import AuditLog, DesignIntelligenceRecord, IndustryProfile, KnowledgeItem, Source, Technology
from app.schemas import ReviewDecision


class DashboardQueryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        source = Source(name="W3C", url="https://www.w3.org/WAI/", source_type="standard")
        self.db.add(source)
        self.db.flush()
        self.db.add_all(
            [
                KnowledgeItem(
                    title="Contrast criterion",
                    normalized_title="contrast criterion",
                    category="accessibility",
                    summary="A sourced pending note.",
                    review_status="pending_review",
                    source_id=source.id,
                ),
                Technology(name="Three.js", category="3D and web graphics", review_status="pending_research"),
                IndustryProfile(name="Healthcare", slug="healthcare", profile_data={}, review_status="pending_research"),
                DesignIntelligenceRecord(
                    domain="typography",
                    title="Serif classification",
                    normalized_title="serif classification",
                    record_data={"summary": "Classify the forms; do not infer suitability."},
                    review_status="pending_review",
                ),
                DesignIntelligenceRecord(
                    domain="colour_accessibility",
                    title="Contrast rule",
                    normalized_title="contrast rule",
                    record_data={"summary": "Measure rendered color pairs."},
                    review_status="pending_review",
                ),
                DesignIntelligenceRecord(
                    domain="motion_pattern",
                    title="Scroll-linked motion",
                    normalized_title="scroll-linked motion",
                    record_data={"pattern_category": "scroll_linked", "recommended_technologies": ["CSS", "GSAP"], "summary": "Source-backed draft."},
                    review_status="pending_review",
                ),
            ]
        )
        self.db.commit()

    def tearDown(self) -> None:
        self.db.close()
        self.engine.dispose()

    def test_overview_uses_database_counts_and_review_statuses(self) -> None:
        result = dashboard_overview(self.db, "admin")
        self.assertEqual(result["knowledge_total"], 1)
        self.assertEqual(result["knowledge_by_status"], {"pending_review": 1})
        self.assertEqual(result["source_total"], 1)
        self.assertEqual(result["technology_total"], 1)
        self.assertEqual(result["industry_total"], 1)
        self.assertEqual(result["categories"], [{"category": "accessibility", "count": 1}])

    def test_catalogue_sections_return_real_rows_and_research_status(self) -> None:
        technology = dashboard_catalogue(self.db, "admin", "technologies")
        topic = dashboard_catalogue(self.db, "admin", "typography")
        color_topics = dashboard_catalogue(self.db, "admin", "colors")
        self.assertEqual(technology[0]["name"], "Three.js")
        self.assertEqual(technology[0]["review_status"], "pending_research")
        self.assertEqual(topic[0]["name"], "Serif classification")
        self.assertEqual(topic[0]["summary"], "Classify the forms; do not infer suitability.")
        self.assertEqual(color_topics[0]["name"], "Contrast rule")

    def test_jobs_are_empty_when_no_work_has_been_recorded(self) -> None:
        self.assertEqual(dashboard_jobs(self.db, "admin", 100), [])
        self.assertEqual(dashboard_recent_audit(self.db, "admin", 20), [])

    def test_motion_catalogue_filters_and_review_are_persisted(self) -> None:
        rows = dashboard_catalogue(self.db, "admin", "motion", category="scroll_linked", technology="GSAP")
        self.assertEqual([row["name"] for row in rows], ["Scroll-linked motion"])
        record = self.db.query(DesignIntelligenceRecord).filter_by(domain="motion_pattern").one()
        from fastapi import HTTPException
        with self.assertRaises(HTTPException):
            review_motion_record(record.id, ReviewDecision(status="approved"), self.db, "admin")
        result = review_motion_record(record.id, ReviewDecision(status="research_required", note="Verify source material"), self.db, "admin")
        self.assertEqual(result["review_status"], "research_required")
        audit = self.db.query(AuditLog).filter_by(entity_id=record.id).one()
        self.assertEqual(audit.action, "design_intelligence_record.reviewed")


if __name__ == "__main__":
    unittest.main()
