"""Run with python tests/visual_benchmark.py from backend. Disposable fixtures only."""
from collections import defaultdict
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import sys
from uuid import NAMESPACE_URL, uuid5

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import select
from app.models import AuditLog, Source
from app.schemas import ReviewDecision
from app.review_service import apply_review
from app.visual_intelligence.catalogue import create_proposal
from app.visual_intelligence.direction import DirectionRequest, recommend_direction
from app.creative_engine.typography_contracts import EngineTypographyRequest, EngineCapabilities
from app.typography_intelligence.eligibility import EvaluationOptions
from app.typography_intelligence.contracts import RecommendationRequest
from typography_benchmark_fixtures import synthetic_catalogue
from visual_fixtures import typed, palette, layout, database, approve
from test_visual_components import component_data, interaction_data
from app.visual_intelligence.contracts import Domain, VisualRequest
from app.visual_intelligence.service import recommend

DATA = Path(__file__).parent / "fixtures/visual_benchmark.v1.json"
CAPS = ["colour-tokens", "art-direction", "component-patterns", "grid-layout",
        "responsive-layout", "collapsible-navigation"]


def ident(name):
    return str(uuid5(NAMESPACE_URL, "synthetic-m19-benchmark/" + name))


def catalogue():
    engine, db = synthetic_catalogue()
    source = Source(id=ident("source"), name="Synthetic visual evaluation", url="https://example.org/visual")
    db.add(source)
    db.commit()
    approval = ReviewDecision(status="approved", note="Synthetic fixture review", source_inspected=True,
        claim_supported=True, classification_appropriate=True, limitations_accurate=True)
    def create(name, payload, approved=True):
        payload["name"] = name
        row = create_proposal(db, payload, source.id, "synthetic-author")
        original_id = row.id
        row.id = ident(name)
        for event in db.scalars(select(AuditLog).where(AuditLog.entity_id == original_id)):
            event.entity_id = row.id
        db.commit()
        if approved:
            apply_review(db, "design", row, approval, "synthetic-reviewer")
            event = db.scalar(select(AuditLog).where(AuditLog.entity_id == row.id,
                AuditLog.action == "design_intelligence_record.reviewed"))
            event.id = ident("review/" + name)
            event.created_at = datetime(2026, 1, 1, 12)
            db.commit()
        return row.id
    groups = {
        "calm": ["healthcare", "professional-services", "education"],
        "product": ["saas", "ecommerce", "finance"],
        "expressive": ["creative-studio", "hospitality"],
    }
    for group, categories in groups.items():
        p = palette()
        p["suitability"] = {"categories": categories}
        if group != "calm":
            p["attributes"]["swatches"].append({"id": "accent", "value":
                "#005A87" if group == "product" else "#8A3B12"})
            for theme in p["attributes"]["themes"]:
                theme["roles"]["accent"] = "accent"
        colour = create(group + " palette", p)
        l = layout()
        l["suitability"] = {"categories": categories}
        if group == "product":
            l["attributes"]["family"] = "grid"
        if group == "expressive":
            l["attributes"]["family"] = "editorial"
        spatial = create(group + " layout", l)
        art = typed("art_direction", "art-direction", {"categories": ["illustration" if group != "expressive" else "photography"],
            "lighting": "soft" if group == "calm" else "natural", "perspective": "eye-level", "depth": "flat",
            "colour_treatment": "Synthetic treatment", "background": "Plain", "sequencing": ["Context before detail"],
            "palette_id": colour, "layout_id": spatial})
        art["suitability"] = {"categories": categories}
        create(group + " art", art)
        interaction = create(group + " interaction", interaction_data())
        component = component_data(interaction_id=interaction)
        component["suitability"] = {"categories": categories}
        component["attributes"]["allowed_layouts"] = ["content-first", "grid", "editorial"]
        create(group + " button", component)
    create("pending palette", palette(), approved=False)
    return engine, db


def request_for(brief):
    typography = EngineTypographyRequest(context=RecommendationRequest(usage={"commercial": True},
        required_scripts=["Latn"], required_languages=["en"]), capabilities=EngineCapabilities(
        formats=["woff2"], weights=[400], variable_fonts=True, scripts=["Latn"], fluid_sizes=True,
        breakpoints=True, token_output=True, css_properties=True, generic_fallbacks=True,
        script_fallbacks=True, relative_units=True, text_resize=True, spacing_overrides=True),
        evaluation=EvaluationOptions(deployment="self_hosted"))
    return DirectionRequest(context={"business_category": brief["category"], "business_description": brief["description"],
        "purpose": "editorial", "audience": [brief["audience"]], "personality": [brief["personality"]]},
        primary_conversion=brief["conversion"], component_types=["button"], capabilities={"supported": CAPS},
        typography=typography)


def signature(direction):
    if not direction:
        return None
    system = direction.typography.decision.system
    palette = direction.palette.payload.attributes
    swatches = {s.id: s.value.upper() for s in palette.swatches}
    values = {"palette": {t.mode: {role: swatches[key] for role, key in t.roles.items()} for t in palette.themes},
        "typography": [(r.key, r.font.family_name, r.font.weight, r.font.style,
                        [p.size_px for p in r.points]) for r in system.roles],
        "layout": {"family": direction.layout.payload.attributes.family,
                   "steps": [s.model_dump(mode="json") for s in direction.layout.payload.attributes.steps]},
        "imagery": direction.art_direction.payload.attributes.model_dump(mode="json",
                     exclude={"palette_id", "layout_id"}),
        "components": [{"type": c.payload.attributes.component_type, "treatment": c.payload.attributes.treatment,
                        "slots": [s.name for s in c.payload.attributes.slots]} for c in direction.components]}
    values["direction"] = sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()
    return values


def evaluate(db, briefs):
    rows, diversity = [], defaultdict(set)
    for brief in briefs:
        result = recommend_direction(db, request_for(brief))
        d = result.selected
        sig = signature(d)
        if sig:
            for key, value in sig.items():
                diversity[key].add(json.dumps(value, sort_keys=True))
        rows.append({"brief": brief["id"], "status": result.status, "signature": sig,
            "metrics": {
                "context_matches": next((r.points for r in d.ranking if r.dimension == "context"), None) if d else None,
                "coherence_conflicts": sum(c.state == "conflict" for c in d.checks) if d else None,
                "evidence_coverage": sum(bool(c.evidence) for c in [d.palette, d.layout, d.art_direction, *d.components])
                    if d else None,
                "explanation_checks": len(d.checks) if d else None,
                "feasibility": result.capability_state,
                "responsive_steps": len(d.layout.payload.attributes.steps) if d else None,
                "accessibility_checks": sum(c.rule == "text-contrast" and c.state == "pass" for c in d.checks) if d else None,
                "performance": "unmeasured", "knowledge_status": result.status}})
    return {"schema_version": "visual_evaluation.v1", "briefs": rows,
        "distinct_signatures": {k: len(v) for k, v in sorted(diversity.items())},
        "subjective_review": ["contextual suitability", "visual coherence", "appropriate diversity"],
        "performance": "Requires rendered measurements; no aggregate quality score."}


def integrity_checks(db, brief):
    request = request_for(brief)
    request.forbidden_colours = ["#111111"]
    forbidden = recommend_direction(db, request).status
    request = request_for(brief)
    request.capabilities.supported = []
    capability = recommend_direction(db, request).status
    engine, isolated, source = database()
    try:
        empty = recommend_direction(isolated, request_for(brief)).status
        create_proposal(isolated, palette(), source.id, "synthetic-author")
        pending = recommend(isolated, Domain.COLOUR_PALETTE, VisualRequest(context={"purpose": "editorial"})).status
        image = typed("imagery", "image", {"category": "photography", "subject": "Synthetic reference",
            "decorative": True, "description_intent": "Illustrative test",
            "asset": {"reference": "https://example.org/image", "classification": "unknown"}})
        approve(isolated, source, image)
        unverified = recommend(isolated, Domain.IMAGERY, VisualRequest(context={"purpose": "editorial"},
            required_permissions=["website"], capabilities={"supported": ["image-assets"]})).status
        return {"empty": empty, "pending_only": pending, "forbidden_colour": forbidden,
                "missing_capability": capability, "unverified_asset": unverified}
    finally:
        isolated.close()
        engine.dispose()


if __name__ == "__main__":
    engine, db = catalogue()
    try:
        briefs = json.loads(DATA.read_text(encoding="utf-8"))["briefs"]
        report = evaluate(db, briefs)
        report["integrity_cases"] = integrity_checks(db, briefs[0])
        print(json.dumps(report, indent=2, sort_keys=True))
    finally:
        db.close()
        engine.dispose()
