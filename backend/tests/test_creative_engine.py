import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import Session, sessionmaker

from app.creative_engine.evidence import retrieve_evidence
from app.creative_engine.evaluation import FICTIONAL_CASES, evaluate_fictional_cases
from app.creative_engine.reasoning import plan_retrieval, validate_decision_evidence
from app.creative_engine.schemas import CreativeBriefRequest, CreativeBlueprint, CreativeDecisionObject, ProfileAttribute, validate_blueprint_evidence
from app.creative_engine.service import understand_brand
from app.creative_engine.providers import ProviderUnavailable
from app.db import Base, get_db
from app.main import app
from app.models import KnowledgeItem, Source


class CreativeEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)
        self.sessions = sessionmaker(bind=self.engine)

        def override_db():
            session = self.sessions()
            try:
                yield session
            finally:
                session.close()

        app.dependency_overrides[get_db] = override_db
        self.client = TestClient(app)

    def tearDown(self):
        self.db.close()
        self.engine.dispose()
        app.dependency_overrides.pop(get_db, None)

    def test_mock_profile_labels_user_facts_and_missing_fields(self):
        request = CreativeBriefRequest.model_validate({"brand": {
            "name": "Northstar", "business_description": "Independent furniture maker"
        }})
        profile = understand_brand(request)
        supplied = [attribute for attribute in profile.attributes if attribute.value is not None]
        self.assertTrue(all(attribute.provenance == "user_provided" for attribute in supplied if attribute.attribute != "brand_personality"))
        self.assertIn("target_audience", profile.missing_information)
        self.assertEqual(profile.assumptions, [])

    def test_profile_provenance_minimal_input_unknowns_and_inference(self):
        request = CreativeBriefRequest.model_validate({"brand": {"name": "Tiny Learners", "business_description": "A playful learning game for children"}})
        profile = understand_brand(request)
        attributes = {attribute.attribute: attribute for attribute in profile.attributes}
        self.assertEqual(attributes["brand_personality"].provenance, "system_inference")
        self.assertEqual(attributes["brand_personality"].confidence, "low")
        self.assertEqual(attributes["target_audience"].provenance, "unknown")
        self.assertIn("target_audience", profile.missing_information)
        self.assertEqual(attributes["brand_colors"].value, None)
        self.assertIn("target audience", " ".join(profile.questions))
        self.assertTrue(all(attribute.provenance != "source_supported" for attribute in profile.attributes))

    def test_unverified_assumption_has_explicit_provenance(self):
        assumption = ProfileAttribute(attribute="positioning", value="premium", provenance="unverified_assumption",
                                      confidence="low", explanation="Possible interpretation; not confirmed.",
                                      missing_information=["Confirm intended market position."])
        self.assertEqual(assumption.provenance, "unverified_assumption")
        self.assertEqual(assumption.evidence_ids, [])

    def test_complete_user_profile_and_design_knowledge_separation(self):
        request = CreativeBriefRequest.model_validate({"brand": {
            "name": "Fable Clock", "business_description": "Luxury watchmaker", "industry": "Watches",
            "business_model": "Direct to consumer", "products_services": ["Mechanical watches"],
            "target_audience": ["Collectors"], "brand_personality": ["precise", "understated"],
            "market_positioning": "Independent premium watches", "differentiators": ["In-house movement"],
            "objectives": ["Book appointments"], "desired_action": "Schedule a viewing",
            "restrictions": ["No autoplay"], "existing_visual_identity": {"colors": ["#202020"]}
        }})
        profile = understand_brand(request, self.db)
        values = {attribute.attribute: attribute for attribute in profile.attributes}
        self.assertEqual(values["industry"].provenance, "user_provided")
        self.assertEqual(values["target_audience"].value, ["Collectors"])
        self.assertEqual(profile.missing_information, [])
        self.assertTrue(all(not attribute.evidence_ids for attribute in profile.attributes))

    def test_design_evidence_is_separate_and_not_brand_source_proof(self):
        source = Source(name="General design guide", url="https://example.test/design")
        item = KnowledgeItem(title="Luxury typography guidance", normalized_title="luxury typography guidance", knowledge_type="curated", category="typography", summary="General editorial typography pattern.", evidence_classification="design_pattern", review_status="approved", source=source, source_locator="Guide section")
        self.db.add(item)
        self.db.commit()
        request = CreativeBriefRequest.model_validate({"brand": {"name": "Clock Co", "business_description": "Luxury watch design"}})
        profile = understand_brand(request, self.db)
        self.assertTrue(profile.design_knowledge)
        self.assertEqual(profile.design_knowledge[0].evidence_id, item.id)
        self.assertEqual(profile.design_knowledge[0].relationship, "general_design_knowledge")
        self.assertNotIn(item.id, {identifier for attribute in profile.attributes for identifier in attribute.evidence_ids})
        self.assertEqual(next(a for a in profile.attributes if a.attribute == "industry").provenance, "unknown")

    def test_pending_and_rejected_design_evidence_excluded(self):
        records = [
            KnowledgeItem(title="Pending typography pattern", normalized_title="pending typography pattern", knowledge_type="draft", category="typography", summary="Pending pattern", review_status="pending_review"),
            KnowledgeItem(title="Rejected typography pattern", normalized_title="rejected typography pattern", knowledge_type="draft", category="typography", summary="Rejected pattern", review_status="rejected"),
        ]
        self.db.add_all(records)
        self.db.commit()
        profile = understand_brand(CreativeBriefRequest.model_validate({"brand": {"name": "Type Co", "business_description": "Typography design"}}), self.db)
        self.assertFalse({record.id for record in records} & {item.evidence_id for item in profile.design_knowledge})

    def test_profile_is_stable_and_distinct_across_ten_fictional_businesses(self):
        cases = [
            ("Aster Dental", "Family dental clinic", "Healthcare"),
            ("Copper Finch", "Small-batch coffee roaster", "Food and beverage"),
            ("Northwall Security", "Cybersecurity software for banks", "Software"),
            ("Moss & Beam", "Handmade furniture workshop", "Home goods"),
            ("River Signal", "River habitat conservation nonprofit", "Nonprofit"),
            ("Lantern Farm", "Farm stay and orchard tours", "Hospitality"),
            ("Bright Acorn", "Playful reading games for children", "Education"),
            ("GaugeWorks", "Industrial sensor manufacturer", "Manufacturing"),
            ("Open Door Legal", "Community legal aid clinic", "Legal services"),
            ("Supper Map", "Weekly meal planning subscription", "Subscription service"),
        ]
        profiles = []
        for name, description, industry in cases:
            req = CreativeBriefRequest.model_validate({"brand": {"name": name, "business_description": description, "industry": industry}})
            first = understand_brand(req).model_dump(mode="json")
            second = understand_brand(req).model_dump(mode="json")
            self.assertEqual(first, second)
            profiles.append(first)
        self.assertEqual(len({profile["attributes"][0]["value"] for profile in profiles}), 10)
        self.assertEqual(len({profile["attributes"][2]["value"] for profile in profiles}), 10)

    def test_evidence_excludes_pending_and_carries_source_metadata(self):
        source = Source(name="Reviewed guide", url="https://example.test/guide", license="CC BY 4.0", repository_revision="abc123")
        approved = KnowledgeItem(title="Accessible navigation", normalized_title="accessible navigation", knowledge_type="curated", category="accessibility", summary="Navigation guidance.", evidence_classification="standard_or_regulation", review_status="approved", source=source, source_locator="Criterion 2.1.1")
        pending = KnowledgeItem(title="Pending navigation", normalized_title="pending navigation", knowledge_type="ai_draft", category="accessibility", summary="Unreviewed claim.", review_status="pending_review")
        self.db.add_all([approved, pending])
        self.db.commit()

        evidence = retrieve_evidence(self.db, ["accessible navigation"])
        self.assertEqual([item["knowledge_item_id"] for item in evidence["items"]], [approved.id])
        self.assertEqual(evidence["items"][0]["source"]["repository_revision"], "abc123")

    def test_retrieval_cap_is_bounded(self):
        with self.assertRaises(ValueError):
            retrieve_evidence(self.db, ["ux"], limit_per_query=11)

    def test_blueprint_validator_rejects_unknown_citations(self):
        raw = {"schema_version": "creative_blueprint.v1", "executive_concept": "Concept",
               "brand_analysis": [{"decision": "Positioning", "rationale": "Fit", "evidence_ids": ["missing"], "origin": "knowledge_supported"}],
               "design_direction": [{"decision": "Direction", "rationale": "Fit", "origin": "interpretation"}],
               "color_system": [{"decision": "Color", "rationale": "Fit", "origin": "interpretation"}],
               "typography": [{"decision": "Type", "rationale": "Fit", "origin": "interpretation"}],
               "pages": ["Home"], "navigation": {"decision": "Header", "rationale": "Fit", "origin": "interpretation"},
               "homepage_sections": [{"title": "Hero", "purpose": "Orient visitors", "content_direction": "Clear promise"}],
               "inner_page_concepts": [{"decision": "About", "rationale": "Explain the business", "origin": "interpretation"}],
               "ux_conversion": [{"decision": "CTA", "rationale": "Direct next step", "origin": "interpretation"}],
               "content_direction": [{"decision": "Voice", "rationale": "Reflect supplied brief", "origin": "interpretation"}],
               "imagery_direction": [{"decision": "Photography", "rationale": "Show product", "origin": "interpretation"}],
               "accessibility": ["Keyboard operable"], "responsive_behavior": ["Single column on narrow screens"],
               "technical_stack": [{"decision": "Static first", "rationale": "Low complexity", "origin": "interpretation"}],
               "performance": ["Optimize images"], "implementation_instructions": ["Build semantic HTML"], "master_prompt": "Build this site."}
        blueprint = CreativeBlueprint.model_validate(raw)
        with self.assertRaises(ValueError):
            validate_blueprint_evidence(blueprint, set())

    def test_api_blueprint_preview_returns_complete_stateless_response(self):
        payload = {"brand": {"name": "Northstar", "business_description": "Independent furniture maker",
                             "target_audience": ["Homeowners"], "objectives": ["Generate enquiries"],
                             "desired_action": "Request a consultation", "website_url": "http://127.0.0.1:9/private"}}
        response = self.client.post("/api/v1/creative/blueprint-preview", json=payload)
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["schema_version"], "creative_blueprint.v1")
        self.assertIn("brand_profile", body)
        self.assertIn("missing_information", body)
        self.assertIn("assumptions", body)
        self.assertIn("evidence", body)
        blueprint = body["blueprint"]
        expected = {"executive_concept", "brand_analysis", "design_direction", "color_system", "typography", "pages", "navigation", "homepage_sections", "inner_page_concepts", "ux_conversion", "content_direction", "imagery_direction", "accessibility", "responsive_behavior", "technical_stack", "performance", "implementation_instructions", "master_prompt"}
        self.assertTrue(expected.issubset(blueprint))
        self.assertEqual(self.db.query(KnowledgeItem).count(), 0)
        self.assertEqual(self.db.query(Source).count(), 0)

    def test_api_rejects_incomplete_and_extra_input(self):
        missing = self.client.post("/api/v1/creative/blueprint-preview", json={"brand": {"name": "Northstar"}})
        self.assertEqual(missing.status_code, 422)
        extra = self.client.post("/api/v1/creative/blueprint-preview", json={"brand": {"name": "Northstar", "business_description": "Maker", "unknown": True}})
        self.assertEqual(extra.status_code, 422)

    def test_profile_api_returns_v2_provenance_contract(self):
        response = self.client.post("/api/v1/creative/brand-profile", json={"brand": {
            "name": "Aster Dental", "business_description": "A neighborhood dental clinic"
        }})
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["schema_version"], "brand_profile.v2")
        attributes = {attribute["attribute"]: attribute for attribute in payload["attributes"]}
        self.assertEqual(attributes["brand_name"]["provenance"], "user_provided")
        self.assertEqual(attributes["target_audience"]["provenance"], "unknown")
        self.assertEqual(attributes["industry"]["evidence_ids"], [])
        self.assertIn("design_knowledge", payload)

    def test_api_excludes_unapproved_evidence_and_preserves_approved_citations(self):
        source = Source(name="Trusted source", url="https://example.test", license="CC BY 4.0")
        approved = KnowledgeItem(title="Accessible navigation", normalized_title="accessible navigation", knowledge_type="curated", category="accessibility", summary="Keyboard navigation guidance", evidence_classification="standard_or_regulation", review_status="approved", source=source, source_locator="Criterion 2.1.1")
        pending = KnowledgeItem(title="Unreviewed accessibility", normalized_title="unreviewed accessibility", knowledge_type="ai_draft", category="accessibility", summary="unreviewed", review_status="pending_review")
        self.db.add_all([approved, pending])
        self.db.commit()
        response = self.client.post("/api/v1/creative/blueprint-preview", json={"brand": {"name": "Northstar", "business_description": "Accessible navigation service"}})
        self.assertEqual(response.status_code, 200)
        ids = {item["knowledge_item_id"] for item in response.json()["evidence"]}
        self.assertIn(approved.id, ids)
        self.assertNotIn(pending.id, ids)

    def test_api_provider_unavailable_is_sanitized(self):
        with patch("app.main.build_blueprint_preview", side_effect=ProviderUnavailable("sensitive provider detail")):
            response = self.client.post("/api/v1/creative/blueprint-preview", json={"brand": {"name": "Northstar", "business_description": "Maker"}})
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"], {"code": "creative_provider_unavailable"})
        self.assertNotIn("sensitive", response.text)

    def test_complete_website_blueprint_api_honors_explicit_direction_and_is_stateless(self):
        source = Source(name="Learning accessibility standard", url="https://example.test/standard")
        approved = KnowledgeItem(title="Approved accessible learning layout", normalized_title="approved accessible learning layout", knowledge_type="curated", category="accessibility", summary="Color contrast and accessibility guidance for keyboard use in learning interfaces.", evidence_classification="standard_or_regulation", review_status="approved", source=source, source_locator="Criterion 2.1.1")
        pending = KnowledgeItem(title="Pending animation claims", normalized_title="pending animation claims", knowledge_type="draft", category="motion", summary="Animation performance and engagement claims.", review_status="pending_review")
        self.db.add_all([approved, pending])
        self.db.commit()
        brand = {"name": "Bright Acorn", "business_description": "Playful reading games for children",
                 "industry": "Education", "business_model": "Family subscription",
                 "products_services": ["Reading games"], "target_audience": ["Children and parents"],
                 "market_positioning": "Playful practice for early readers", "objectives": ["Start a trial"],
                 "desired_action": "Start a trial", "restrictions": ["No animation"],
                 "existing_visual_identity": {"colors": ["#315B68"]}}
        directions = self.client.post("/api/v1/creative/directions", json={"brand": brand}).json()
        selected = directions["directions"][0]
        before = (self.db.query(KnowledgeItem).count(), self.db.query(Source).count())
        response = self.client.post("/api/v1/creative/blueprint", json={
            "brand": brand, "selected_direction_id": selected["direction_id"],
            "available_directions": directions["directions"], "additional_instructions": "Keep curriculum facts verified."
        })
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["schema_version"], "website_blueprint_response.v1")
        self.assertEqual(body["selected_direction"]["direction_id"], selected["direction_id"])
        blueprint = body["blueprint"]
        self.assertEqual(blueprint["schema_version"], "website_blueprint.v1")
        for key in ("executive_summary", "visual_strategy", "color_system", "typography_system", "pages",
                    "header_navigation", "footer", "ux_conversion_strategy", "content_storytelling",
                    "imagery_visual_assets", "motion_interaction_3d", "responsive_behavior",
                    "accessibility_performance", "technical_implementation", "decisions", "completeness", "design_system"):
            self.assertIn(key, blueprint)
        design_system = blueprint["design_system"]
        self.assertEqual(design_system["schema_version"], "design_system.v1")
        self.assertEqual(design_system["strategy_signals"]["primary_conversion"]["value"], "start a trial")
        self.assertEqual(design_system["strategy_unknowns"], [])
        self.assertEqual(design_system["decisions"]["color"]["origin"], "user_provided")
        self.assertEqual(design_system["interaction_patterns"][-1]["pattern"], "motion")
        self.assertIn("No motion recommendations", design_system["interaction_patterns"][-1]["behavior"])
        self.assertTrue(all(token["value"].startswith("#") for token in design_system["color_tokens"]))
        self.assertEqual(design_system["validation"]["evidence_ids_validated"], True)
        self.assertIn("Programs and learning paths", [page["name"] for page in blueprint["pages"]])
        self.assertEqual(blueprint["motion_interaction_3d"]["recommendations"], [])
        self.assertEqual(blueprint["color_system"][0]["provenance"], "user_provided")
        self.assertIsInstance(blueprint["color_system"][0]["contrast_checks"][0]["ratio"], (int, float))
        evidence_ids = {item["evidence_id"] for item in body["evidence"]}
        self.assertIn(approved.id, evidence_ids)
        self.assertNotIn(pending.id, evidence_ids)
        self.assertTrue(all(set(item["evidence_ids"]) <= evidence_ids for item in blueprint["decisions"]))
        for page in blueprint["pages"]:
            self.assertTrue(page["sections"])
            for section in page["sections"]:
                self.assertTrue(section["purpose"] and section["rationale"])
                self.assertTrue(set(section["decision_ids"]) <= {d["decision_id"] for d in blueprint["decisions"]})
                self.assertTrue(set(section["evidence_ids"]) <= evidence_ids)
        self.assertEqual(before, (self.db.query(KnowledgeItem).count(), self.db.query(Source).count()))

    def test_design_system_patterns_follow_strategy_and_selected_direction(self):
        briefs = [
            {"name": "Focused Tool", "business_description": "A specialist workflow software product for engineers",
             "business_model": "Self-service SaaS", "products_services": ["Issue workflow"],
             "target_audience": ["Software engineers"], "market_positioning": "Focused specialist workflow",
             "desired_action": "Start a trial"},
            {"name": "Team Platform", "business_description": "A broad work platform for product, engineering, finance, and operations teams",
             "business_model": "Enterprise SaaS", "products_services": ["Planning and reporting platform"],
             "target_audience": ["Product teams", "Engineering teams", "Finance leaders", "Operations"],
             "market_positioning": "Shared platform across functions", "desired_action": "Request a demo"},
        ]
        systems = []
        for brand in briefs:
            directions = self.client.post("/api/v1/creative/directions", json={"brand": brand}).json()
            response = self.client.post("/api/v1/creative/blueprint", json={
                "brand": brand, "selected_direction_id": directions["directions"][0]["direction_id"],
            })
            self.assertEqual(response.status_code, 200, response.text)
            systems.append(response.json()["blueprint"]["design_system"])
        self.assertNotEqual(systems[0]["strategy_signals"]["primary_conversion"]["value"], systems[1]["strategy_signals"]["primary_conversion"]["value"])
        self.assertNotEqual(systems[0]["strategy_signals"]["content_need"]["value"], systems[1]["strategy_signals"]["content_need"]["value"])
        self.assertNotEqual(systems[0]["component_patterns"][1]["selection"], systems[1]["component_patterns"][1]["selection"])
        for system in systems:
            self.assertEqual(system["schema_version"], "design_system.v1")
            self.assertTrue(all(decision["rationale"] and decision["origin"] for decision in system["decisions"].values()))

    def test_complete_blueprint_requires_selection_for_ambiguous_input(self):
        response = self.client.post("/api/v1/creative/blueprint", json={
            "brand": {"name": "New Service", "business_description": "A new local service"}
        })
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["detail"]["code"], "direction_selection_required")

    def test_complete_blueprint_rejects_unknown_direction_and_invalid_input(self):
        payload = {"brand": {"name": "Aster", "business_description": "Luxury watchmaker", "industry": "Watches"},
                   "selected_direction_id": "fabricated-direction"}
        response = self.client.post("/api/v1/creative/blueprint", json=payload)
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["detail"]["code"], "blueprint_input_mismatch")
        invalid = self.client.post("/api/v1/creative/blueprint", json={"brand": {"name": "Missing description"}})
        self.assertEqual(invalid.status_code, 422)
        invalid_color = self.client.post("/api/v1/creative/blueprint", json={
            "brand": {"name": "Bad palette", "business_description": "A service", "existing_visual_identity": {"colors": ["red"]}},
            "selected_direction_id": "clear-service"
        })
        self.assertEqual(invalid_color.status_code, 422)

    def test_complete_blueprint_provider_failure_is_sanitized(self):
        with patch("app.main.build_website_blueprint", side_effect=ProviderUnavailable("private provider detail")):
            response = self.client.post("/api/v1/creative/blueprint", json={
                "brand": {"name": "Aster", "business_description": "Luxury watchmaker", "industry": "Watches"},
                "selected_direction_id": "craft-provenance"
            })
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"], {"code": "creative_provider_unavailable"})
        self.assertNotIn("private", response.text)

    def test_complete_blueprints_cover_ten_fictional_brands_deterministically(self):
        cases = [
            ("Aster Chronometry", "Independent luxury mechanical watchmaker", "Watches"),
            ("Bright Acorn", "Playful reading games for children", "Education"),
            ("Moss & Beam", "Premium handmade walnut furniture", "Furniture"),
            ("Copper Finch", "Small batch coffee subscription", "Food and beverage"),
            ("River Signal", "Community river conservation nonprofit", "Nonprofit"),
            ("Aster Dental", "Family dental clinic", "Healthcare"),
            ("Northwall", "Cybersecurity services for financial firms", "Professional services"),
            ("Lantern Farm", "Farm stay and orchard tours", "Hospitality"),
            ("GaugeWorks", "Industrial sensor manufacturer", "Manufacturing"),
            ("CourseFoundry", "Technical certification learning platform", "Education"),
        ]
        for name, description, industry in cases:
            brand = {"name": name, "business_description": description, "industry": industry,
                     "target_audience": ["Customers"], "objectives": ["Learn more"], "desired_action": "Contact us"}
            first_directions = self.client.post("/api/v1/creative/directions", json={"brand": brand}).json()
            payload = {"brand": brand, "selected_direction_id": first_directions["directions"][0]["direction_id"]}
            first = self.client.post("/api/v1/creative/blueprint", json=payload)
            second = self.client.post("/api/v1/creative/blueprint", json=payload)
            self.assertEqual(first.status_code, 200, f"{name}: {first.text}")
            self.assertEqual(first.json(), second.json())
            self.assertGreaterEqual(len(first.json()["blueprint"]["pages"]), 3)

    def test_directions_return_distinct_concepts_and_withhold_recommendation_when_sparse(self):
        response = self.client.post("/api/v1/creative/directions", json={"brand": {
            "name": "Bright Acorn", "business_description": "Learning games for children"
        }})
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["schema_version"], "creative_directions.v1")
        self.assertEqual(len(body["directions"]), 2)
        self.assertNotEqual(body["directions"][0]["layout_principles"], body["directions"][1]["layout_principles"])
        self.assertNotEqual(body["directions"][0]["ux_interaction_philosophy"], body["directions"][1]["ux_interaction_philosophy"])
        self.assertEqual(body["comparison"]["recommendation_status"], "needs_more_information")
        self.assertIsNone(body["comparison"]["recommended_direction_id"])

    def test_direction_archetypes_differ_across_industries(self):
        watches = self.client.post("/api/v1/creative/directions", json={"brand": {
            "name": "Aster", "business_description": "Luxury watchmaker", "industry": "Watches"
        }}).json()
        education = self.client.post("/api/v1/creative/directions", json={"brand": {
            "name": "Acorn", "business_description": "Learning games for children", "industry": "Education"
        }}).json()
        self.assertEqual(watches["directions"][0]["direction_id"], "craft-provenance")
        self.assertEqual(education["directions"][0]["direction_id"], "playful-learning")
        self.assertNotEqual(watches["directions"][0]["core_concept"], education["directions"][0]["core_concept"])

    def test_same_industry_different_positioning_changes_directions(self):
        first = self.client.post("/api/v1/creative/directions", json={"brand": {
            "name": "Metal One", "business_description": "Engineering-led watchmaker", "industry": "Watches",
            "market_positioning": "Precision instruments for collectors"
        }}).json()
        second = self.client.post("/api/v1/creative/directions", json={"brand": {
            "name": "Metal Two", "business_description": "Independent handmade watchmaker", "industry": "Watches",
            "market_positioning": "Hand-finished heirloom pieces"
        }}).json()
        self.assertEqual(first["directions"][0]["direction_id"], "precision-instrument")
        self.assertNotEqual(first["directions"][0]["name"], second["directions"][0]["name"])
        self.assertNotEqual(first["directions"][0]["core_concept"], second["directions"][0]["core_concept"])

    def test_direction_decisions_link_only_approved_relevant_evidence(self):
        source = Source(name="Accessibility pattern source", url="https://example.test/accessibility")
        approved = KnowledgeItem(title="Accessible keyboard contrast patterns", normalized_title="accessible keyboard contrast patterns", knowledge_type="curated", category="accessibility", summary="Accessibility contrast keyboard responsive design guidance.", evidence_classification="design_pattern", review_status="approved", source=source, source_locator="Guide section")
        pending = KnowledgeItem(title="Pending motion performance", normalized_title="pending motion performance", knowledge_type="draft", category="motion", summary="Motion reduced motion performance recommendations.", review_status="pending_review")
        rejected = KnowledgeItem(title="Rejected type guidance", normalized_title="rejected type guidance", knowledge_type="draft", category="typography", summary="Typography readability hierarchy.", review_status="rejected")
        self.db.add_all([approved, pending, rejected])
        self.db.commit()
        response = self.client.post("/api/v1/creative/directions", json={"brand": {
            "name": "Northwall", "business_description": "Cybersecurity services for small businesses"
        }})
        self.assertEqual(response.status_code, 200)
        evidence_ids = {evidence["evidence_id"] for evidence in response.json()["evidence"]}
        decision_ids = {evidence_id for direction in response.json()["directions"] for decision in direction["decisions"] for evidence_id in decision["evidence_ids"]}
        self.assertIn(approved.id, evidence_ids)
        self.assertNotIn(pending.id, evidence_ids)
        self.assertNotIn(rejected.id, evidence_ids)
        self.assertLessEqual(decision_ids, evidence_ids)
        supported = [decision for direction in response.json()["directions"] for decision in direction["decisions"] if decision["evidence_ids"]]
        self.assertTrue(supported)
        self.assertTrue(all({"decision_category", "retrieval_intent", "retrieval_mode", "rank_score", "reason", "limitations"} <= set(decision["evidence_relationships"][0]) for decision in supported))
        references = {item["evidence_id"]: item for item in response.json()["evidence"]}
        self.assertTrue(all(references[decision["evidence_ids"][0]]["decision_relevance"] for decision in supported))
        self.assertTrue(all(references[decision["evidence_ids"][0]]["knowledge_item_id"] == decision["evidence_ids"][0] for decision in supported))
        self.assertTrue(all(references[decision["evidence_ids"][0]]["review_status"] == "approved" for decision in supported))

    def test_direction_no_evidence_reports_gap_and_preserves_unknowns(self):
        first = self.client.post("/api/v1/creative/directions", json={"brand": {
            "name": "Unknown Co", "business_description": "A new service"
        }}).json()
        second = self.client.post("/api/v1/creative/directions", json={"brand": {
            "name": "Unknown Co", "business_description": "A new service"
        }}).json()
        self.assertEqual(first, second)
        self.assertEqual(first["evidence"], [])
        self.assertTrue(first["comparison"]["knowledge_gaps"])
        self.assertTrue(first["brand_profile"]["missing_information"])
        self.assertEqual(first["comparison"]["recommendation_status"], "needs_more_information")

    def test_directions_api_rejects_invalid_input(self):
        response = self.client.post("/api/v1/creative/directions", json={"brand": {"name": "Missing description"}})
        self.assertEqual(response.status_code, 422)

    def test_profile_aware_retrieval_plan_is_bounded_and_adaptive(self):
        sparse = understand_brand(CreativeBriefRequest.model_validate({"brand": {"name": "Unknown", "business_description": "New service"}}))
        detailed = understand_brand(CreativeBriefRequest.model_validate({"brand": {
            "name": "Course Foundry", "business_description": "Technical learning platform",
            "industry": "Education", "business_model": "Subscription", "target_audience": ["Developers"],
            "market_positioning": "Formal technical certification", "brand_personality": ["precise"]
        }}))
        self.assertLessEqual(len(plan_retrieval(sparse)), 4)
        self.assertLess(len(plan_retrieval(sparse)), len(plan_retrieval(detailed)))
        self.assertIn("audience_ux", {intent for intent, _ in plan_retrieval(detailed)})

    def test_decision_evidence_validator_rejects_fabricated_and_irrelevant_ids(self):
        fabricated = CreativeDecisionObject(decision_id="x", category="typography", recommendation="Readable type", reasoning="Rationale", confidence="low", evidence_ids=["missing"], evidence_relationships=[{"evidence_id": "missing", "relationship": "claimed support"}])
        with self.assertRaisesRegex(ValueError, "approved retrieved"):
            validate_decision_evidence(fabricated, {})
        irrelevant = {"item": {"title": "Farm volunteer stories", "category": "community", "summary": "Volunteer activities", "review_status": "approved"}}
        decision = CreativeDecisionObject(decision_id="x", category="typography", recommendation="Readable type", reasoning="Rationale", confidence="low", evidence_ids=["item"], evidence_relationships=[{"evidence_id": "item", "relationship": "claimed support"}])
        with self.assertRaisesRegex(ValueError, "not sufficiently relevant"):
            validate_decision_evidence(decision, irrelevant)

    def test_recommendation_requires_confirmed_context_and_conflicts_withhold(self):
        conflict = self.client.post("/api/v1/creative/directions", json={"brand": {
            "name": "Motion Maybe", "business_description": "Service company",
            "target_audience": ["Managers"], "market_positioning": "Technical service",
            "objectives": ["Request a demo"], "preferences": ["Use animation in the interface"],
            "restrictions": ["No animation or motion"]
        }}).json()
        self.assertEqual(conflict["comparison"]["recommendation_status"], "needs_more_information")
        self.assertTrue(any("conflict" in question for direction in conflict["directions"] for question in direction["unresolved_questions"]))

    def test_repeatable_fictional_evaluation_suite(self):
        first = evaluate_fictional_cases(self.db)
        second = evaluate_fictional_cases(self.db)
        self.assertGreaterEqual(len(FICTIONAL_CASES), 15)
        self.assertEqual(first, second)
        self.assertEqual(first["case_count"], len(FICTIONAL_CASES))
        self.assertEqual(first["failed_cases"], [])
        self.assertTrue(all(first["contrastive_checks"].values()))
