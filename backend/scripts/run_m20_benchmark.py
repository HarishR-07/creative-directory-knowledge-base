"""Run the transparent M20 decision benchmark against synthetic reviewed fixtures."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(BACKEND / "tests"))

from app.m20.contracts import M20Request
from app.m20.integrated_contracts import IntegratedExperienceRequest
from app.visual_intelligence.direction import DirectionRequest
from app.m20.service import (recommend_composition, recommend_integrated, recommend_interaction,
                             recommend_motion, recommend_spatial)
from visual_fixtures import approve, database, typed


def fixture_payloads(db, source):
    suitability = {"categories": [], "purposes": []}
    for category, businesses in (("button_feedback", ["saas", "ecommerce", "professional-services"]),
            ("scroll_reveal", ["education", "hospitality", "creative-studio"]),
            ("status_feedback", ["healthcare", "finance"])):
        motion = typed("motion", "technique", {"category": category, "purpose": "confirm-action",
            "trigger": "user-action", "duration_ms": 160, "easing": "ease-out", "repetition": "once",
            "playback": "state_driven", "reduced_motion_alternative": "Use a static label and state change.",
            "accessibility": ["Do not encode state through motion alone."],
            "performance": ["Use transform or opacity."], "responsive": ["Keep behavior brief and touch-compatible."]},
            "Synthetic " + category + " motion")
        motion["suitability"].update({"categories": businesses, "purposes": []})
        approve(db, source, motion)
    categories = ["navigation", "form", "content_disclosure", "search", "filter", "commerce", "booking", "enquiry"]
    for category in categories:
        interaction = typed("interaction", "pattern", {"category": category, "user_intent": "Complete the brief's primary task.",
            "states": ["initial", "success"], "transitions": [{"from_state": "initial", "action": "complete",
                "to_state": "success", "feedback": "Show a clear success message."}],
            "keyboard": ["Operate with keyboard."], "focus_management": ["Keep focus visible."],
            "touch": ["Use a sufficiently sized target."], "semantic_control": "button",
            "screen_reader_feedback": ["Announce state changes."], "journey_role": "primary-task"},
            "Synthetic " + category + " interaction")
        interaction["suitability"].update(suitability)
        approve(db, source, interaction)
    use_cases = ["education", "science", "data_explanation", "product_visualisation", "architecture",
                 "spatial_storytelling", "brand_experience", "editorial"]
    for use_case in use_cases:
        spatial = typed("spatial_storytelling", "pattern", {"use_case": use_case, "presentation": "interactive_exploration",
            "communication_value": "Explore spatial relationships that are difficult to convey in a static view.",
            "two_d_alternative": "Use labelled views, SVG diagrams or interactive 2D panels.",
            "use_3d_when": ["Spatial inspection changes understanding."],
            "prefer_2d_when": ["Device or network budgets are constrained."], "model_complexity": "medium",
            "loading_strategy": ["Load only after user intent."], "fallback": "Show labelled static views.",
            "keyboard_controls": ["Expose labelled keyboard controls."],
            "text_equivalent": "Describe the key spatial relationships.",
            "reduced_motion_alternative": "Use a fixed view."}, "Synthetic " + use_case + " spatial option")
        spatial["suitability"].update(suitability)
        spatial["constraints"] = {"capabilities": ["interactive-3d"]}
        approve(db, source, spatial)
    composition = typed("experience_composition", "composition", {"beats": [
        {"order": 0, "phase": "opening", "intent": "Establish context", "motion_intensity": "still"},
        {"order": 1, "phase": "discovery", "intent": "Explain the offer", "motion_intensity": "subtle"},
        {"order": 2, "phase": "interaction", "intent": "Support the primary task", "motion_intensity": "still"},
        {"order": 3, "phase": "conversion", "intent": "Make the next action clear", "motion_intensity": "still"}],
        "pacing": ["Allow reading pauses."], "hierarchy": ["Protect the primary action."],
        "reduced_motion_sequence": ["Static opening", "Readable details", "Clear task", "Conversion"]},
        "Synthetic ordered experience")
    composition["suitability"].update(suitability)
    approve(db, source, composition)


def run():
    fixture = json.loads((BACKEND / "tests/fixtures/m20_benchmark.v1.json").read_text(encoding="utf-8"))
    engine, db, source = database()
    try:
        fixture_payloads(db, source)
        rows, totals = [], {key: 0 for key in ("motion_appropriateness", "interaction_quality",
            "spatial_suitability", "composition", "cross_domain_coherence", "evidence_traceability",
            "explainability", "accessibility", "performance_awareness", "responsiveness",
            "technical_feasibility")}
        diversity = set()
        for brief in fixture["cases"]:
            context = {"business_category": brief["category"], "business_description": brief["description"],
                "purpose": brief["purpose"], "audience": [brief["audience"]], "personality": [brief["personality"]],
                "primary_conversion": brief["conversion"], "content_density": brief["density"],
                "product_complexity": brief["complexity"]}
            request = M20Request(context=context, reduced_motion=brief["reduced_motion"],
                target_device=brief["device"], performance_budget=brief["budget"],
                interaction_needs=[brief["interaction"]],
                capabilities={"supported": ["interactive-3d"] if brief["supports_3d"] else []})
            motion = recommend_motion(db, request)
            interaction = recommend_interaction(db, request)
            spatial = recommend_spatial(db, request)
            composition = recommend_composition(db, request)
            visual_context = {**context}
            visual_request = DirectionRequest(context=visual_context, primary_conversion=brief["conversion"],
                content_density=brief["density"], product_complexity=brief["complexity"])
            integrated = recommend_integrated(db, IntegratedExperienceRequest(visual=visual_request,
                experience=request))
            selected = [motion.selected, interaction.selected, spatial.selected, composition.selected]
            score = {
                "motion_appropriateness": motion.status == "recommended" and bool(motion.selected.payload.attributes.purpose)
                    and bool(motion.selected.payload.attributes.trigger) and bool(motion.accessibility),
                "interaction_quality": interaction.status == "recommended" and bool(interaction.selected.payload.attributes.transitions)
                    and bool(interaction.selected.payload.attributes.user_intent) and bool(interaction.accessibility),
                "spatial_suitability": spatial.approach == brief["expected_spatial"],
                "composition": composition.status == "recommended",
                "cross_domain_coherence": any(c.rule == "brief-alignment" and c.state == "pass" for c in integrated.checks)
                    and not integrated.conflicts,
                "evidence_traceability": all(c is None or bool(c.evidence) for c in selected),
                "explainability": all(bool(d.reasons) for d in (motion, interaction, spatial, composition))
                    and all(bool(d.selected.evidence) if d.selected else d.status != "recommended"
                            for d in (motion, interaction, spatial, composition)),
                "accessibility": all(not d.selected or bool(d.accessibility) for d in (motion, interaction, spatial, composition)),
                "performance_awareness": all(not d.selected or bool(d.performance) for d in (motion, interaction, spatial, composition)),
                "responsiveness": all(not d.selected or bool(d.responsive) for d in (motion, interaction, spatial, composition)),
                "technical_feasibility": all(not d.selected or d.approach == "prefer_2d" or
                    d.selected.payload.required_capabilities() <= set(request.capabilities.supported)
                    for d in (motion, interaction, spatial, composition)),
            }
            for key, value in score.items():
                totals[key] += int(value)
            if motion.selected:
                diversity.add(motion.selected.payload.attributes.category)
            rows.append({"case": brief["id"], "score": score,
                "approaches": {"motion": motion.status, "interaction": interaction.status,
                    "spatial": spatial.approach, "composition": composition.status}})
        count = len(rows)
        report = {"schema_version": "m20_benchmark_report.v1", "fixture": fixture["schema_version"],
            "method": fixture["method"], "cases": rows,
            "scores": {key: {"points": value, "possible": count, "rate": round(value / count, 3)}
                       for key, value in totals.items()},
            "motion_direction_diversity": {"distinct_categories": len(diversity), "observed": sorted(diversity)},
            "limitations": ["Synthetic, internally approved benchmark fixtures are not production knowledge.",
                "Scores validate rule behavior and provenance plumbing, not subjective design quality or measured performance.",
                "Cross-domain visual direction quality requires approved M18/M19 knowledge and human review."]}
        print(json.dumps(report, indent=2))
    finally:
        db.close()
        engine.dispose()


if __name__ == "__main__":
    run()
