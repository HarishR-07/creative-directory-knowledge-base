from datetime import date
import json
import unittest

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.creative_engine.evaluation import RETRIEVAL_EVALUATION_CASES, evaluate_retrieval_cases
from app.creative_engine.evidence import assess_evidence_relevance, rank_relevant_evidence, retrieve_evidence
from app.creative_engine.knowledge_quality import ENTITY_MODELS, build_knowledge_audit
from app.db import Base
from app.models import (
    ColorPalette, ColorSwatch, DesignExample, DesignIntelligenceRecord, DesignObservation,
    IndustryProfile, KnowledgeFacet, KnowledgeItem, Source, Technology,
)


class KnowledgeQualityTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_audit_counts_quality_coverage_and_priorities_without_mutation(self):
        complete = Source(name="Reviewed reference", url="https://example.test/guide", license="CC BY 4.0",
                          repository_revision="rev-1", last_verified_date=date(2026, 1, 1))
        incomplete = Source(name="Incomplete reference")
        sensitive = Source(name="Potentially sensitive URL", url="https://person:credential@example.test/private?token=should-not-print")
        approved = KnowledgeItem(title="Healthcare typography guidance", normalized_title="healthcare typography guidance",
                                 knowledge_type="curated", category="typography",
                                 summary="Typography guidance improves readable healthcare instructions and patient-facing labels for diverse users.",
                                 evidence_classification="research_finding", review_status="approved", source=complete,
                                 source_locator="Study section")
        untraceable = KnowledgeItem(title="Accessibility patterns", normalized_title="accessibility patterns",
                                    knowledge_type="curated", category="accessibility",
                                    summary="Accessibility guidance for keyboard use, screen reader labels and clear focus states.",
                                    review_status="approved")
        pending = KnowledgeItem(title="Short draft", normalized_title="short draft", knowledge_type="ai_draft",
                                category="layout", summary="Layout notes", review_status="pending_review", source=incomplete)
        rejected = KnowledgeItem(title="Rejected idea", normalized_title="rejected idea", knowledge_type="draft",
                                 category="motion", summary="Rejected content is never used to support decisions.", review_status="rejected")
        archived = KnowledgeItem(title="Old archive", normalized_title="old archive", knowledge_type="curated",
                                 category="imagery", summary="Archived imagery record for historical review only.", review_status="archived")
        sensitive_item = KnowledgeItem(title="Private source review", normalized_title="private source review", knowledge_type="draft",
                                       category="layout", summary="A sufficiently detailed layout note with practical navigation and page hierarchy guidance.",
                                       review_status="pending_review", source=sensitive)
        approved.facets.append(KnowledgeFacet(facet_type="industry", value="Healthcare", normalized_value="healthcare"))
        profile = IndustryProfile(name="Healthcare", slug="healthcare", review_status="pending_research", profile_data={})
        technology = Technology(name="Example framework", category="frontend", review_status="pending_research")
        design_record = DesignIntelligenceRecord(domain="typography", title="Type guidance", normalized_title="type guidance", record_data={}, review_status="pending_review")
        palette = ColorPalette(name="Unreviewed palette", review_status="pending_research")
        palette.swatches.append(ColorSwatch(hex_value="#123456", rgb_r=18, rgb_g=52, rgb_b=86, color_role="primary"))
        example = DesignExample(name="Example site", url="https://example.test", review_status="pending_review")
        example.observations.append(DesignObservation(observation_type="layout", observation="Uses a clear page hierarchy."))
        self.db.add_all([complete, incomplete, sensitive, approved, untraceable, pending, rejected, archived, sensitive_item, profile, technology, design_record, palette, example])
        self.db.commit()
        before = {name: self.db.scalar(select(__import__("sqlalchemy").func.count()).select_from(model)) for name, model in ENTITY_MODELS.items()}

        report = build_knowledge_audit(self.db, as_of=date(2026, 12, 8))
        after = {name: self.db.scalar(select(__import__("sqlalchemy").func.count()).select_from(model)) for name, model in ENTITY_MODELS.items()}

        self.assertEqual(report["database"]["status"], "available")
        self.assertEqual(report["inventory"]["knowledge_items"]["by_status"]["approved"], 2)
        self.assertEqual(report["inventory"]["entity_counts"]["color_palettes"], 1)
        self.assertEqual(report["provenance"]["knowledge_missing_or_invalid_source_reference"], 3)
        self.assertEqual(report["provenance"]["source_records_missing_metadata"]["url"], 1)
        self.assertEqual(report["coverage"]["topics"]["typography"]["state"], "approved_knowledge")
        self.assertEqual(report["coverage"]["industries"]["Healthcare"]["state"], "sparse")
        self.assertEqual(report["retrieval_readiness"]["excluded_by_nonapproved_status"], {"archived": 1, "pending_review": 2, "rejected": 1})
        serialized = json.dumps(report)
        self.assertNotIn("credential", serialized)
        self.assertNotIn("should-not-print", serialized)
        self.assertEqual(before, after)
        priorities = {row["record_id"]: row for row in report["review"]["prioritized_records"]}
        self.assertEqual(priorities[untraceable.id]["priority"], "high")
        self.assertTrue(priorities[pending.id]["quality_concerns"])
        self.assertIsNone(priorities[pending.id]["automated_correctness_score"])

    def test_empty_inventory_is_reported_without_invented_coverage(self):
        report = build_knowledge_audit(self.db, as_of=date(2026, 12, 8))
        self.assertEqual(report["inventory"]["total_records"], 0)
        self.assertEqual(report["inventory"]["knowledge_items"]["by_status"]["approved"], 0)
        self.assertEqual(report["coverage"]["topics"]["accessibility"]["state"], "no_knowledge")

    def test_audit_flags_possible_conflicts_and_broad_outcome_claims_read_only(self):
        source = Source(name="Conflict audit source", url="https://example.test/checkout")
        first = KnowledgeItem(title="Checkout account creation prompt", normalized_title="checkout account creation prompt",
            knowledge_type="curated", category="ux", summary="Always require account creation before checkout; this will increase conversion.",
            details="Scope: one synthetic example. Limitation: not generalizable.", evidence_classification="expert_recommendation",
            review_status="pending_review", source=source)
        second = KnowledgeItem(title="Checkout account creation choice", normalized_title="checkout account creation choice",
            knowledge_type="curated", category="ux", summary="Never require account creation before checkout.",
            details="Scope: one synthetic example. Limitation: not generalizable.", evidence_classification="expert_recommendation",
            review_status="pending_review", source=source)
        self.db.add_all([first, second])
        self.db.commit()
        before_count = self.db.query(KnowledgeItem).count()
        report = build_knowledge_audit(self.db, as_of=date(2026, 12, 8))
        after_count = self.db.query(KnowledgeItem).count()
        self.assertEqual(before_count, after_count)
        findings = report["quality_findings"]["recommended_improvements"]
        self.assertTrue(any(row.get("record_type") == "possible_conflict_candidate" for row in findings))
        first_priority = next(row for row in report["review"]["prioritized_records"] if row["record_id"] == first.id)
        self.assertIn("Absolute or outcome language needs human scope verification", first_priority["quality_concerns"])
        self.assertTrue(any("no contradiction is asserted" in row.get("finding", "") for row in findings if row.get("record_type") == "possible_conflict_candidate"))

    def test_stale_source_is_flagged_for_review_without_changing_approval(self):
        source = Source(name="Old but approved source", url="https://example.test", license="CC BY 4.0",
                        repository_revision="old-revision", last_verified_date=date(2020, 1, 1))
        item = KnowledgeItem(title="Old source typography", normalized_title="old source typography", knowledge_type="curated",
                             category="typography", summary="Typography and readability guidance for long form page headings and text.",
                             review_status="approved", source=source)
        self.db.add(item)
        self.db.commit()
        report = build_knowledge_audit(self.db, as_of=date(2026, 12, 8))
        self.assertEqual(len(report["provenance"]["stale_source_verifications_over_730_days"]), 1)
        self.assertEqual(item.review_status, "approved")
        self.assertFalse(report["provenance"]["source_authority_assessed"])

    def test_uninitialized_database_is_reported_as_unavailable_not_empty(self):
        engine = create_engine("sqlite://")
        with Session(engine) as session:
            report = build_knowledge_audit(session)
        engine.dispose()
        self.assertEqual(report["database"]["status"], "unavailable")
        self.assertIsNone(report["inventory"])
        self.assertTrue(report["database"]["read_only"])

    def test_relevance_gate_uses_category_topic_and_facets_not_keyword_score_alone(self):
        intended = {"knowledge_item_id": "good", "title": "Hospitality booking navigation", "category": "ux",
                    "summary": "Navigation and user experience guidance for booking steps.", "evidence_classification": "research_finding", "review_status": "approved",
                    "rank_score": 0.01, "facets": {"industry": ["hospitality"]}, "source": {"url": "https://example.test/guide"},
                    "source_locator": "Section 2"}
        lexical_decoy = {**intended, "knowledge_item_id": "wrong-industry", "rank_score": 0.99,
                         "facets": {"industry": ["healthcare"]}}
        wrong_category = {**intended, "knowledge_item_id": "wrong-category", "category": "color", "rank_score": 0.98}
        pending = {**intended, "knowledge_item_id": "pending", "review_status": "pending_review"}
        selected, rejected = rank_relevant_evidence([lexical_decoy, wrong_category, pending, intended],
            decision_category="ux", topic_terms="user experience booking navigation", industry="Hospitality")
        self.assertEqual([row["knowledge_item_id"] for row in selected], ["good"])
        self.assertEqual({row["reason"] for row in rejected}, {"industry_facet_mismatch", "decision_knowledge_category_mismatch", "review_status_not_approved"})
        self.assertEqual(selected[0]["relevance"]["relationship"], "directly_relevant_design_guidance")

    def test_relevance_gate_requires_item_level_source_traceability(self):
        item = {"title": "Responsive booking navigation", "category": "ux", "summary": "Navigation guidance for booking steps and responsive controls.",
                "review_status": "approved", "evidence_classification": "research_finding", "facets": {},
                "source": {"url": "https://example.test/guide"}, "source_locator": "Section 3"}
        arguments = {"decision_category": "ux", "topic_terms": "booking navigation responsive"}
        self.assertTrue(assess_evidence_relevance(item, **arguments)["eligible"])
        self.assertEqual(assess_evidence_relevance({**item, "source": None}, **arguments)["rejection_reason"], "traceable_source_missing")
        self.assertEqual(assess_evidence_relevance({**item, "source": {"url": "javascript:alert(1)"}}, **arguments)["rejection_reason"], "traceable_source_missing")
        self.assertEqual(assess_evidence_relevance({**item, "source_locator": None}, **arguments)["rejection_reason"], "source_locator_missing")

    def test_database_retrieval_admits_only_approved_records(self):
        statuses = ("approved", "draft", "pending_review", "rejected", "archived")
        source = Source(name="Retrieval source", url="https://example.test/retrieval")
        self.db.add_all([
            KnowledgeItem(title=f"Keyboard guidance {status}", normalized_title=f"keyboard guidance {status}",
                          knowledge_type="curated", category="accessibility",
                          summary="Keyboard accessibility guidance for focus and readable interface controls.",
                          evidence_classification="research_finding", review_status=status, source=source,
                          source_locator="Synthetic retrieval fixture")
            for status in statuses
        ])
        self.db.commit()
        result = retrieve_evidence(self.db, ["keyboard accessibility focus interface"], limit_per_query=10)
        self.assertEqual(len(result["items"]), 1)
        self.assertEqual(result["items"][0]["review_status"], "approved")

    def test_general_relevant_knowledge_is_labeled_without_inventing_brand_support(self):
        item = {"knowledge_item_id": "general", "title": "Responsive service navigation", "category": "layout",
                "summary": "Navigation and information architecture for clear service pages.", "review_status": "approved",
                "evidence_classification": "design_pattern", "facets": {}, "source": {"url": "https://example.test/guide"},
                "source_locator": "Section 1"}
        assessment = assess_evidence_relevance(item, decision_category="layout", topic_terms="layout navigation information architecture", industry="Healthcare")
        self.assertTrue(assessment["eligible"])
        self.assertEqual(assessment["relationship"], "general_design_knowledge")
        self.assertTrue(any("Source provenance metadata is incomplete" in note for note in assessment["limitations"]))
        self.assertTrue(any("do not establish" in note for note in assessment["limitations"]))

    def test_synthetic_retrieval_evaluation_covers_ten_contexts_deterministically(self):
        first = evaluate_retrieval_cases()
        second = evaluate_retrieval_cases()
        self.assertEqual(len(RETRIEVAL_EVALUATION_CASES), 10)
        self.assertEqual(first, second)
        self.assertEqual(first["passed_cases"], 10)
        self.assertEqual(first["failed_cases"], [])
