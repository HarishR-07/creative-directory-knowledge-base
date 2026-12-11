from types import SimpleNamespace
import unittest

from app.creative_engine.design_system import build_design_system
from app.creative_engine.schemas import BrandBrief
from app.creative_engine.strategy import StrategySignal, WebsiteStrategy


class DesignSystemTests(unittest.TestCase):
    def _build(self, brand_data, model_signal="SaaS subscription", audience_signal="one stated audience"):
        def signal(value, source_attributes=None):
            return StrategySignal(value=value, origin="system_inference", confidence="low", source_attributes=source_attributes or [], rationale="Deterministic test signal.")

        strategy = WebsiteStrategy(
            business_model=signal(model_signal, ["brand.business_model"]),
            audience_emphasis=signal(audience_signal, ["brand.target_audience"]),
            journey=signal("direct trial, enrollment, or purchase"),
            primary_conversion=signal("Start a trial", ["brand.desired_user_action"]),
            proof_need=signal("verified proof"), content_need=signal("long-form reading"),
            product_complexity=signal("low complexity"), trust_requirement=signal("scope clarity"), unknowns=[],
        )
        direction = SimpleNamespace(
            colour_strategy="Use supplied colors", typography_strategy="Readable hierarchy",
            imagery_approach="Use verified assets", ux_interaction_philosophy="Keep controls clear",
            motion_recommendations=[],
        )
        return build_design_system(BrandBrief.model_validate(brand_data), strategy, direction, [])

    def test_explicit_style_cues_change_supported_visual_roles(self):
        editorial = self._build({"name": "A", "business_description": "Research reports", "brand_personality": ["editorial", "crafted", "warm"]})
        playful = self._build({"name": "B", "business_description": "Learning games", "brand_personality": ["playful"]})

        self.assertEqual(editorial.color_tokens[-1].origin, "system_inference")
        self.assertEqual(editorial.typography_roles[0].family, "Georgia")
        self.assertEqual(editorial.typography_roles[1].line_height, 1.65)
        self.assertEqual(playful.color_tokens[-1].value, "#60459A")
        self.assertEqual(playful.typography_roles[0].family, "system-ui")
        self.assertNotEqual(editorial.color_tokens[-1].value, playful.color_tokens[-1].value)

    def test_supplied_color_is_preserved_and_low_contrast_is_flagged(self):
        design = self._build({"name": "A", "business_description": "A service", "existing_visual_identity": {"colors": ["#FFFF00"]}})
        self.assertEqual(design.color_tokens[-1].value, "#FFFF00")
        self.assertEqual(design.color_tokens[-1].origin, "user_provided")
        self.assertEqual(len(design.validation["text_contrast_failures"]), 1)

    def test_pending_knowledge_cannot_appear_as_design_evidence(self):
        def signal(value):
            return StrategySignal(value=value, origin="system_inference", confidence="low", source_attributes=[], rationale="Test.")
        strategy = WebsiteStrategy(**{name: signal(value) for name, value in {
            "business_model": "model", "audience_emphasis": "audience", "journey": "journey",
            "primary_conversion": "action", "proof_need": "proof", "content_need": "content",
            "product_complexity": "simple", "trust_requirement": "trust",
        }.items()}, unknowns=[])
        direction = SimpleNamespace(colour_strategy="", typography_strategy="", imagery_approach="", ux_interaction_philosophy="", motion_recommendations=[])
        pending = SimpleNamespace(category="color", evidence_id="pending-color", relationship="directly_relevant_design_guidance", review_status="pending")
        design = build_design_system(BrandBrief(name="A", business_description="A service"), strategy, direction, [pending])
        self.assertNotIn("pending-color", design.validation["evidence_ids"])
        self.assertEqual(design.color_tokens[-1].evidence_ids, [])
        self.assertTrue(design.decisions["interaction"].constraints_considered)

    def test_sparse_identity_stays_provisional_and_exposes_unknowns(self):
        design = self._build({"name": "A", "business_description": "A service"})
        self.assertEqual(design.color_tokens[-1].origin, "provisional")
        self.assertEqual(design.decisions["color"].confidence, "unknown")
        self.assertIn("visual_personality_and_color_direction", design.visual_unknowns)
        self.assertTrue(design.decisions["color"].alternatives_considered)

    def test_audience_and_business_model_shape_components_not_visual_identity(self):
        one = self._build({"name": "A", "business_description": "A service", "business_model": "Subscription", "target_audience": ["Individual users"]})
        other = self._build({"name": "B", "business_description": "A service", "business_model": "Appointment", "target_audience": ["Customers", "Partners"]}, "appointment service", "multiple audiences")
        self.assertIn("product evaluation", next(item.selection for item in one.component_patterns if item.pattern == "conversion_flow"))
        self.assertIn("service fit", next(item.selection for item in other.component_patterns if item.pattern == "conversion_flow"))
        self.assertEqual(next(item.selection for item in other.component_patterns if item.pattern == "content_path"), "role-based routes")
        self.assertEqual(one.color_tokens[-1].value, "#315B68")
        self.assertEqual(one.color_tokens[-1].value, other.color_tokens[-1].value)

    def test_strategy_signals_and_unknowns_are_preserved(self):
        def signal(value, origin="unknown", confidence="unknown", source_attributes=None):
            return StrategySignal(
                value=value,
                origin=origin,
                confidence=confidence,
                source_attributes=source_attributes or [],
                rationale="Test signal rationale.",
            )

        strategy = WebsiteStrategy(
            business_model=signal("business model unconfirmed"),
            audience_emphasis=signal("audience unconfirmed"),
            journey=signal("conversion journey unconfirmed"),
            primary_conversion=signal("primary action unconfirmed"),
            proof_need=signal("verified service, product, or process proof"),
            content_need=signal("offer explanation and decision-critical details"),
            product_complexity=signal("product complexity unconfirmed"),
            trust_requirement=signal("scope, process, and fulfillment clarity"),
            unknowns=["target_audience", "desired_user_action"],
        )
        direction = SimpleNamespace(
            colour_strategy="Calm clarity",
            typography_strategy="Direct and legible hierarchy",
            imagery_approach="Use verified service imagery.",
            ux_interaction_philosophy="Keep the path understandable.",
            motion_recommendations=["Use motion only for meaningful state changes."],
        )
        brand = BrandBrief(name="Example", business_description="An example service.")

        design_system = build_design_system(brand, strategy, direction, [])

        self.assertEqual(design_system.schema_version, "design_system.v1")
        self.assertEqual(design_system.strategy_unknowns, ["target_audience", "desired_user_action"])
        self.assertEqual(len(design_system.strategy_signals), 8)
        self.assertEqual(design_system.strategy_signals["audience_emphasis"].value, "audience unconfirmed")
        self.assertTrue(all(token.value.startswith("#") for token in design_system.color_tokens))
        self.assertTrue(design_system.validation["evidence_ids_validated"])


if __name__ == "__main__":
    unittest.main()
