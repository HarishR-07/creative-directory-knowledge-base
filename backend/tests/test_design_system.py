from types import SimpleNamespace
import unittest

from app.creative_engine.design_system import build_design_system
from app.creative_engine.schemas import BrandBrief
from app.creative_engine.strategy import StrategySignal, WebsiteStrategy


class DesignSystemTests(unittest.TestCase):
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
