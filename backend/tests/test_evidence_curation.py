"""Deterministic tests for typed, sourced, human-reviewed industry knowledge."""

import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from alembic import command
from alembic.config import Config
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import create_engine, inspect, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.creative_engine.evidence import assess_evidence_relevance, retrieve_evidence
from app.creative_engine.reasoning import generate_creative_directions
from app.creative_engine.service import understand_brand
from app.db import Base
from app.main import review_knowledge
from app.models import IndustryProfile, KnowledgeFacet, KnowledgeItem, Source
from app.schemas import KnowledgeCreate, ManualIngestionCreate, ReviewDecision

BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_ROOT.parent


class EvidenceCurationTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_classification_is_enum_validated_and_ingestion_fields_are_preserved(self):
        with self.assertRaises(ValidationError):
            KnowledgeCreate(title="Bad classification", category="ux", summary="text", evidence_classification="guess")
        request = ManualIngestionCreate(source_id="s", title="Title", category="ux", summary="Summary",
            extracted_text="Supplied text", evidence_classification="research_finding", source_locator="Section 2")
        self.assertEqual(request.evidence_classification, "research_finding")
        self.assertEqual(request.source_locator, "Section 2")
        assessment = assess_evidence_relevance({"review_status": "approved", "evidence_classification": "invented",
            "category": "ux", "title": "Navigation", "summary": "Navigation user experience design.", "facets": {}},
            decision_category="ux", topic_terms="navigation user experience")
        self.assertFalse(assessment["eligible"])
        self.assertEqual(assessment["rejection_reason"], "evidence_classification_invalid")

    def test_human_approval_requires_classification_and_traceable_source(self):
        item = KnowledgeItem(title="Unclassified", normalized_title="unclassified", knowledge_type="draft",
            category="ux", summary="A sufficiently long example summary for review.", review_status="pending_review")
        self.db.add(item)
        self.db.commit()
        with self.assertRaises(HTTPException) as raised:
            review_knowledge(item.id, ReviewDecision(status="approved"), self.db, "reviewer")
        self.assertEqual(raised.exception.status_code, 422)
        self.assertEqual(item.review_status, "pending_review")
        item.evidence_classification = "research_finding"
        self.db.commit()
        with self.assertRaises(HTTPException) as raised:
            review_knowledge(item.id, ReviewDecision(status="approved"), self.db, "reviewer")
        self.assertEqual(raised.exception.status_code, 422)
        item.source = Source(name="Reviewed source", url="https://example.test/source")
        self.db.commit()
        complete = ReviewDecision(status="approved", note="Verified classification and source", source_inspected=True, claim_supported=True, classification_appropriate=True, limitations_accurate=True)
        with self.assertRaises(HTTPException) as raised:
            review_knowledge(item.id, complete, self.db, "reviewer")
        self.assertEqual(raised.exception.status_code, 422)
        item.source_locator = "Section 2: supported claim"
        self.db.commit()
        reviewed = review_knowledge(item.id, complete, self.db, "reviewer")
        self.assertEqual(reviewed.review_status, "approved")

    def test_evidence_adapter_excludes_unclassified_hypotheses_and_unapproved_items(self):
        source = Source(name="Research source", url="https://example.test/research")
        items = [
            KnowledgeItem(title="Classified navigation", normalized_title="classified navigation", knowledge_type="curated",
                category="accessibility", summary="Keyboard accessibility navigation and focus guidance for users.",
                evidence_classification="research_finding", review_status="approved", source=source, source_locator="Criterion 2.1.1"),
            KnowledgeItem(title="Unclassified navigation", normalized_title="unclassified navigation", knowledge_type="curated",
                category="accessibility", summary="Keyboard accessibility navigation and focus guidance for users.", review_status="approved"),
            KnowledgeItem(title="Hypothesis navigation", normalized_title="hypothesis navigation", knowledge_type="curated",
                category="accessibility", summary="Keyboard accessibility navigation and focus guidance for users.",
                evidence_classification="hypothesis", review_status="approved"),
            KnowledgeItem(title="Pending navigation", normalized_title="pending navigation", knowledge_type="curated",
                category="accessibility", summary="Keyboard accessibility navigation and focus guidance for users.",
                evidence_classification="research_finding", review_status="pending_review", source=source),
        ]
        self.db.add_all(items)
        self.db.commit()
        evidence = retrieve_evidence(self.db, ["keyboard accessibility navigation focus"], limit_per_query=10)["items"]
        self.assertEqual([row["knowledge_item_id"] for row in evidence], [items[0].id])
        self.assertEqual(evidence[0]["evidence_classification"], "research_finding")

    def test_evidence_adapter_excludes_missing_url_and_locator(self):
        records = [
            KnowledgeItem(title="Missing locator item", normalized_title="missing locator item", knowledge_type="curated",
                category="accessibility", summary="Keyboard accessibility navigation and focus guidance for users.",
                evidence_classification="research_finding", review_status="approved", source=Source(name="Locator source", url="https://example.test/a")),
            KnowledgeItem(title="Missing URL item", normalized_title="missing url item", knowledge_type="curated",
                category="accessibility", summary="Keyboard accessibility navigation and focus guidance for users.",
                evidence_classification="research_finding", review_status="approved", source_locator="Criterion 2.1.1",
                source=Source(name="URL source")),
        ]
        self.db.add_all(records)
        self.db.commit()
        evidence = retrieve_evidence(self.db, ["keyboard accessibility navigation focus"], limit_per_query=10)["items"]
        self.assertEqual(evidence, [])

    def test_data_driven_profile_pattern_changes_decision_only_when_profile_and_evidence_approved(self):
        source = Source(name="B2B research", url="https://example.test/b2b")
        item = KnowledgeItem(title="Buyer group research", normalized_title="buyer group research", knowledge_type="curated",
            category="layout", summary="B2B buying groups include product users and business decision makers with different content needs.",
            details="Scope and limitations are recorded for this synthetic test fixture.", evidence_classification="research_finding",
            review_status="approved", source=source, source_locator="Section 1")
        item.facets.extend([
            KnowledgeFacet(facet_type="industry", value="b2b_technology", normalized_value="b2b_technology"),
            KnowledgeFacet(facet_type="business_model", value="enterprise_sales", normalized_value="enterprise_sales"),
            KnowledgeFacet(facet_type="audience", value="technical evaluators", normalized_value="technical evaluators"),
        ])
        self.db.add(item)
        self.db.flush()
        profile = IndustryProfile(name="Synthetic B2B profile", slug="synthetic-b2b", review_status="approved", profile_data={
            "industry_category": "b2b_technology", "decision_patterns": [{
                "decision_category": "layout", "business_model_tags": ["enterprise_sales"],
                "audience_tags": ["technical"], "topic_terms": "buying groups product users decision makers",
                "recommendation": "Use separate routes for evaluators and business decision-makers.",
                "evidence_item_ids": [item.id],
            }],
        })
        self.db.add(profile)
        self.db.commit()
        request = {
            "brand": {"name": "Northstar SaaS", "business_description": "B2B software for teams",
                "industry": "B2B SaaS", "business_model": "Enterprise SaaS",
                "target_audience": ["Technical evaluators and business decision-makers"],
                "objectives": ["Support evaluation"], "desired_action": "Request a demo"},
        }
        brand_profile = understand_brand(__import__("app.creative_engine.schemas", fromlist=["CreativeBriefRequest"]).CreativeBriefRequest.model_validate(request), self.db)
        generated = generate_creative_directions(brand_profile, self.db)
        layout_decisions = [decision for direction in generated.directions for decision in direction.decisions if decision.category == "layout"]
        self.assertTrue(layout_decisions)
        self.assertTrue(all(decision.recommendation == "Use separate routes for evaluators and business decision-makers." for decision in layout_decisions))
        self.assertTrue(all(decision.decision_type == "recommendation" for decision in layout_decisions))
        self.assertTrue(all(item.id in decision.evidence_ids for decision in layout_decisions))

        profile.review_status = "pending_review"
        self.db.commit()
        pending_result = generate_creative_directions(brand_profile, self.db)
        pending_layouts = [decision for direction in pending_result.directions for decision in direction.decisions if decision.category == "layout"]
        self.assertTrue(all(decision.decision_type == "system_interpretation" for decision in pending_layouts))

    def test_each_pilot_category_can_apply_only_its_own_approved_profile_pattern(self):
        cases = [
            ("B2B SaaS", "Enterprise SaaS", "Technical evaluators", "b2b_technology", "enterprise_sales", "technical evaluators", "B2B users and decision-makers", "layout", "buying groups decision makers product users"),
            ("Consumer ecommerce", "Ecommerce", "Online shoppers", "consumer_ecommerce", "ecommerce", "online shoppers", "Catalog product attributes", "layout", "product listings attributes product selection"),
            ("Healthcare", "Patient portal", "Patients and caregivers", "healthcare", None, "patients", "Patient portal information structure", "layout", "patient portal information intuitive format"),
        ]
        for index, (industry, model, audience, category, model_facet, audience_facet, title, decision_category, topic_terms) in enumerate(cases):
            source = Source(name=f"Pilot source {index}", url=f"https://example.test/pilot/{index}")
            item = KnowledgeItem(title=title, normalized_title=title.casefold(), knowledge_type="curated",
                category="layout", summary=f"{topic_terms} supports this industry pattern for its intended audience.",
                details="Synthetic test fixture only; not research evidence.", evidence_classification="research_finding",
                review_status="approved", source=source, source_locator="Synthetic fixture section")
            item.facets.append(KnowledgeFacet(facet_type="industry", value=category, normalized_value=category))
            if model_facet:
                item.facets.append(KnowledgeFacet(facet_type="business_model", value=model_facet, normalized_value=model_facet))
            item.facets.append(KnowledgeFacet(facet_type="audience", value=audience_facet, normalized_value=audience_facet))
            self.db.add(item)
            self.db.flush()
            self.db.add(IndustryProfile(name=f"Synthetic pilot {index}", slug=f"synthetic-pilot-{index}", review_status="approved",
                profile_data={"industry_category": category, "decision_patterns": [{
                    "decision_category": decision_category, "business_model_tags": [model_facet] if model_facet else [],
                    "audience_tags": [audience.split()[0].casefold()], "topic_terms": topic_terms,
                    "recommendation": f"Pilot-specific recommendation {index}.", "evidence_item_ids": [item.id],
                }]}))
            self.db.commit()
            request = {"brand": {"name": f"Pilot {index}", "business_description": f"A {industry} business",
                "industry": industry, "business_model": model, "target_audience": [audience],
                "objectives": ["Help users"], "desired_action": "Continue"}}
            from app.creative_engine.schemas import CreativeBriefRequest
            profile = understand_brand(CreativeBriefRequest.model_validate(request), self.db)
            generated = generate_creative_directions(profile, self.db)
            decisions = [decision for direction in generated.directions for decision in direction.decisions if decision.category == decision_category]
            self.assertTrue(decisions, industry)
            self.assertTrue(all(decision.recommendation == f"Pilot-specific recommendation {index}." for decision in decisions), industry)
            self.assertTrue(all(decision.evidence_ids == [item.id] for decision in decisions), industry)

    def test_seeded_research_is_pending_and_source_metadata_is_not_invented(self):
        import scripts.seed_catalogues as seed_catalogues
        with patch.object(seed_catalogues, "SessionLocal", side_effect=lambda: Session(self.engine)), patch.object(seed_catalogues, "SEEDS", REPO_ROOT / "data" / "seeds"):
            seed_catalogues.seed()
            seed_catalogues.seed()
        titles = {
            "B2B buying groups need content for both users and decision-makers",
            "Present B2B integration and compatibility details for technical evaluation",
            "Product listings should expose decision-relevant attributes",
            "Product discovery patterns need to fit the catalog and device context",
            "Checkout account and fulfillment choices should be clear",
            "Patient portal use differs across user and technology-comfort groups",
            "Patient portal information should be presented in an intuitive format",
            "WCAG 2.2 success criteria are testable and technology-neutral",
        }
        records = self.db.scalars(select(KnowledgeItem).where(KnowledgeItem.title.in_(titles))).all()
        self.assertEqual(len(records), 8)
        self.assertTrue(all(row.review_status == "pending_review" and row.source_id and row.evidence_classification for row in records))
        self.assertTrue(all(row.source_locator for row in records))
        self.assertTrue(all(self.db.get(Source, row.source_id).license is None for row in records))
        all_seeded = self.db.scalars(select(KnowledgeItem).where(KnowledgeItem.source_id.is_not(None))).all()
        self.assertEqual(len(all_seeded), 31)
        self.assertTrue(all(row.review_status == "pending_review" for row in all_seeded))
        contrast = self.db.scalar(select(KnowledgeItem).where(
            KnowledgeItem.title == "Text contrast thresholds distinguish normal and large text"))
        review_knowledge(contrast.id, ReviewDecision(status="approved", note="Verified criterion and scope",
            source_inspected=True, claim_supported=True, classification_appropriate=True, limitations_accurate=True),
            self.db, "synthetic-test-reviewer")
        retrieved = retrieve_evidence(self.db, ["contrast normal large text"], limit_per_query=10)["items"]
        matched = next(row for row in retrieved if row["knowledge_item_id"] == contrast.id)
        self.assertEqual(matched["source_locator"], "Success Criterion 1.4.3 Contrast (Minimum); exceptions")
        self.assertEqual(matched["source"]["url"], "https://www.w3.org/TR/WCAG22/")
        self.assertEqual(matched["review_status"], "approved")
        profiles = self.db.scalars(select(IndustryProfile).where(IndustryProfile.slug.in_(["technology-saas", "consumer-ecommerce", "healthcare"]))).all()
        self.assertEqual(len(profiles), 3)
        self.assertTrue(all(row.review_status == "pending_review" for row in profiles))
        self.assertTrue(all(row.profile_data.get("decision_patterns") for row in profiles))
        for profile in profiles:
            for pattern in profile.profile_data["decision_patterns"]:
                self.assertTrue(pattern.get("evidence_item_ids"), profile.slug)
                self.assertTrue(all(self.db.get(KnowledgeItem, identifier).review_status == "pending_review"
                                    for identifier in pattern["evidence_item_ids"]), profile.slug)

    def test_migration_upgrade_and_downgrade_preserve_typed_item_metadata(self):
        old_database_url = os.environ.get("DATABASE_URL")
        with tempfile.TemporaryDirectory() as temporary_directory:
            database_url = f"sqlite:///{(Path(temporary_directory) / 'evidence.sqlite').as_posix()}"
            os.environ["DATABASE_URL"] = database_url
            config = Config(str(BACKEND_ROOT / "alembic.ini"))
            config.set_main_option("script_location", str(BACKEND_ROOT / "migrations"))
            try:
                command.upgrade(config, "head")
                engine = create_engine(database_url)
                try:
                    columns = {column["name"] for column in inspect(engine).get_columns("knowledge_items")}
                    self.assertTrue({"evidence_classification", "source_locator"}.issubset(columns))
                    with Session(engine) as session:
                        source = Source(name="Migration source", url="https://example.test/standard")
                        item = KnowledgeItem(title="Migration item", normalized_title="migration item", knowledge_type="curated",
                            category="accessibility", summary="Migration record", source=source,
                            evidence_classification="standard_or_regulation", source_locator="Criterion 1.4.3")
                        session.add(item)
                        session.commit()
                        loaded = session.scalar(select(KnowledgeItem).where(KnowledgeItem.title == "Migration item"))
                        self.assertEqual(loaded.evidence_classification, "standard_or_regulation")
                        self.assertEqual(loaded.source_locator, "Criterion 1.4.3")
                finally:
                    engine.dispose()
                command.downgrade(config, "0007_source_research_metadata")
                engine = create_engine(database_url)
                try:
                    columns = {column["name"] for column in inspect(engine).get_columns("knowledge_items")}
                    self.assertTrue({"evidence_classification", "source_locator"}.isdisjoint(columns))
                finally:
                    engine.dispose()
            finally:
                if old_database_url is None:
                    os.environ.pop("DATABASE_URL", None)
                else:
                    os.environ["DATABASE_URL"] = old_database_url


if __name__ == "__main__":
    unittest.main()
