import unittest

from app.typography_intelligence.contracts import RecommendationRequest
from app.typography_intelligence.systems import (
    Breakpoint, RoleSpec, ScaleConfig, ScriptOverride, SystemDecision, SystemOptions,
    build_typography_system, default_roles, scale_points, size_at,
)
import test_typography_intelligence_evaluation as fixtures


class TypographySystemTests(unittest.TestCase):
    setUp = fixtures.TypographyEvaluationTests.setUp
    tearDown = fixtures.TypographyEvaluationTests.tearDown
    payload = fixtures.TypographyEvaluationTests.payload
    create = fixtures.TypographyEvaluationTests.create
    setup_classes = fixtures.TypographyEvaluationTests.setup_classes
    family = fixtures.TypographyEvaluationTests.family
    setup_families = fixtures.TypographyEvaluationTests.setup_families

    def build(self, request=None, options=None):
        return build_typography_system(self.db, request or self.request, self.options, options)

    def test_empty_catalogue(self):
        self.setup_classes()
        result = self.build()
        self.assertEqual(result.status, "insufficient_approved_knowledge")
        self.assertIsNone(result.system)

    def test_complete_system_and_roundtrip(self):
        self.setup_families()
        a, b = self.build(), self.build()
        self.assertEqual(a.status, "recommended", a.notice)
        self.assertEqual(a.model_dump_json(), b.model_dump_json())
        self.assertEqual(SystemDecision.model_validate_json(a.model_dump_json()), a)
        self.assertEqual({r.key for r in a.system.roles}, {r.key for r in default_roles()})
        ids = {e.id for e in a.system.evidence}
        self.assertTrue(all(set(r.font.evidence_ids) <= ids for r in a.system.roles))
        self.assertTrue(all(r.fallback_state == "configured_generic" for r in a.system.roles))
        self.assertTrue(all(r.font.licensing.eligibility == "eligible" for r in a.system.roles))

    def test_bounds_interpolation_and_custom_breakpoints(self):
        self.setup_families()
        scale = ScaleConfig(breakpoints=[Breakpoint(width_px=320, base_px=16),
            Breakpoint(width_px=900, base_px=19)], reading_intensity="high", density="high")
        system = self.build(options=SystemOptions(scale=scale)).system
        body = next(r for r in system.roles if r.key == "body")
        self.assertEqual(size_at(body, 200), 16)
        self.assertEqual(size_at(body, 610), 17.5)
        self.assertEqual(size_at(body, 1600), 19)
        self.assertAlmostEqual(body.points[0].line_height, 1.65)
        self.assertTrue(all(p.size_rem > 0 for r in system.roles for p in r.points))

    def test_invalid_hierarchy_and_configuration(self):
        self.setup_families()
        roles = default_roles()
        next(r for r in roles if r.key == "h6").size_multipliers[360] = 2
        result = self.build(options=SystemOptions(scale=ScaleConfig(roles=roles)))
        self.assertEqual(result.status, "policy_restricted")
        with self.assertRaises(ValueError):
            ScaleConfig(breakpoints=[Breakpoint(width_px=800, base_px=16), Breakpoint(width_px=400, base_px=16)])
        with self.assertRaises(ValueError):
            ScaleConfig(foreground="#FFFFFF")
        with self.assertRaises(ValueError):
            ScaleConfig(roles=[*default_roles(), default_roles()[0]])

    def test_accessibility_observations_are_limited(self):
        self.setup_families()
        system = self.build(options=SystemOptions(scale=ScaleConfig(foreground="#000000", background="#FFFFFF"))).system
        checks = {o.rule: o.state for o in system.accessibility}
        self.assertEqual(checks["contrast"], "pass")
        self.assertEqual(checks["zoom"], "unknown")
        system = self.build().system
        self.assertEqual(next(o.state for o in system.accessibility if o.rule == "contrast"), "unknown")

    def test_script_override_requires_approved_asset(self):
        self.setup_classes()
        self.family("Heading", usage=["display"])
        self.family("Body", "example-sans", ["body-text"])
        def cyrillic(p):
            p["assets"][0]["coverage"] = [{"script": "Cyrl", "languages": ["ru"],
                "coverage": "documented", "source_keys": ["example"]}]
        other = self.family("Cyrillic", "example-sans", mutate=cyrillic)
        keys = [r.key for r in default_roles()]
        override = ScriptOverride(role_keys=keys, scripts=["Cyrl"], languages=["ru"], family_id=other.id,
                                  asset_key="example-variable")
        request = self.request.model_copy(update={"required_scripts": ["Latn", "Cyrl"],
                                                  "required_languages": ["en", "ru"]})
        result = self.build(request, SystemOptions(script_overrides=[override]))
        self.assertEqual(result.status, "recommended", result.notice)
        self.assertTrue(all(r.script_fonts[0].font.family.record_id == other.id for r in result.system.roles))
        override.family_id = "00000000-0000-4000-8000-000000000099"
        result = self.build(request, SystemOptions(script_overrides=[override]))
        self.assertEqual(result.status, "insufficient_approved_knowledge")

    def test_missing_coverage_is_never_silently_substituted(self):
        self.setup_families()
        req = self.request.model_copy(update={"required_scripts": ["Deva"]})
        self.assertEqual(self.build(req).status, "insufficient_approved_knowledge")

    def test_no_database_writes(self):
        self.setup_families()
        from sqlalchemy import select
        from app.models import AuditLog, DesignIntelligenceRecord
        def snapshot():
            return (self.db.execute(select(DesignIntelligenceRecord.id, DesignIntelligenceRecord.record_data)
                .order_by(DesignIntelligenceRecord.id)).all(),
                self.db.execute(select(AuditLog.id, AuditLog.details).order_by(AuditLog.id)).all())
        before = snapshot()
        self.build()
        self.assertEqual(before, snapshot())


if __name__ == "__main__":
    unittest.main()
