"""Run M21 against the real pipeline and an isolated, unapproved starter catalogue."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker
from app.db import Base
from app.models import DesignIntelligenceRecord, KnowledgeItem, Source
from app.creative_engine.blueprint import build_website_blueprint
from app.creative_engine.schemas import WebsiteBlueprintRequest
from app.m20.integrated_contracts import IntegratedExperienceRequest
from app.m20.integration import recommend_integrated
from scripts import seed_catalogues

DIMENSIONS = ["business_understanding", "audience_relevance", "originality", "typography",
              "visual_coherence", "motion_suitability", "interaction_quality", "spatial_suitability",
              "accessibility", "technical_feasibility", "explainability", "practical_usefulness"]
BASELINE = {
    "A": [6, 5, 4, 3, 5, 4, 5, 4, 5, 5, 3, 5],
    "B": [6, 5, 4, 3, 4, 4, 5, 4, 5, 5, 3, 5],
    "C": [6, 5, 4, 3, 4, 4, 4, 4, 5, 5, 3, 4],
}


def run():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine)
    seed_catalogues.SessionLocal = sessions
    try:
        seed_catalogues.seed()
        cases = json.loads((ROOT / "knowledge/m21/benchmark_briefs.json").read_text(encoding="utf-8"))
        with sessions() as db:
            inventory = {
                "sources": db.scalar(select(func.count()).select_from(Source)),
                "knowledge_by_state": dict(db.execute(select(KnowledgeItem.review_status, func.count()).group_by(KnowledgeItem.review_status)).all()),
                "design_by_state": dict(db.execute(select(DesignIntelligenceRecord.review_status, func.count()).group_by(DesignIntelligenceRecord.review_status)).all()),
            }
            results = []
            for case in cases:
                brand = case["brand"]
                from app.creative_engine.schemas import CreativeBriefRequest
                from app.creative_engine.service import understand_brand
                from app.creative_engine.reasoning import generate_creative_directions
                brief = CreativeBriefRequest(brand=brand)
                profile = understand_brand(brief, db)
                directions = generate_creative_directions(profile, db)
                selected = directions.directions[0].direction_id
                response = build_website_blueprint(WebsiteBlueprintRequest(
                    brand=brief.brand, selected_direction_id=selected,
                    available_directions=directions.directions, brand_profile=profile), db)
                context = {"business_category": brand.get("industry"), "purpose": brand.get("desired_action"),
                           "business_description": brand.get("business_description"),
                           "primary_conversion": brand.get("desired_action"),
                           "audience": brand.get("target_audience", []), "personality": brand.get("brand_personality", [])}
                integrated = recommend_integrated(db, IntegratedExperienceRequest(
                    visual={"context": context, "primary_conversion": brand.get("desired_action"),
                            "typography": {"capabilities": {}}}, experience={"context": context}))
                system = response.blueprint.design_system
                quality = response.quality_assessment
                # These are observable structural proxies. Designer ratings remain pending.
                checks = [
                    [bool(response.selected_direction), bool(system.strategy_signals), bool(brand.get("desired_action"))],
                    [bool(brand.get("target_audience")), bool(system.decisions["components"].rationale), bool(brand.get("target_audience")) and bool(system.layout_tokens.get("context_composition"))],
                    [len(directions.directions) > 1, bool(system.layout_tokens.get("context_composition")), bool(system.visual_asset_guidance.get("recommendation"))],
                    [len(system.typography_roles) == 3, len({r.family for r in system.typography_roles}) > 1, all("verify" in r.licensing.casefold() for r in system.typography_roles)],
                    [bool(system.color_tokens), bool(system.layout_tokens.get("context_composition")), bool(system.visual_asset_guidance.get("recommendation"))],
                    [bool(system.interaction_patterns), any(p.pattern == "context_feedback" for p in system.interaction_patterns), "reduced" in str(response.blueprint.motion_interaction_3d).casefold()],
                    [bool(system.component_patterns), bool(brand.get("desired_action")), any(p.pattern == "context_feedback" for p in system.interaction_patterns)],
                    [integrated.spatial_storytelling.approach == "prefer_2d", bool(integrated.spatial_storytelling.alternative_text), integrated.spatial_storytelling.status == "recommended"],
                    [bool(system.validation.get("contrast")), bool(response.blueprint.accessibility_performance), "keyboard" in str(system.interaction_patterns).casefold()],
                    [bool(system.layout_tokens), bool(response.blueprint.technical_implementation), bool(system.validation.get("review_required"))],
                    [bool(system.decisions), quality.status == "evidence_backed", quality.directly_supported_count > 0],
                    [bool(response.blueprint.pages), bool(system.layout_tokens.get("context_composition")), bool(quality.limitations)],
                ]
                results.append({"id": case["id"], "baseline_designer_scores": dict(zip(DIMENSIONS, BASELINE[case["id"]], strict=True)) if case["id"] in BASELINE else None,
                                "structural_checks": dict(zip(DIMENSIONS, checks, strict=True)),
                                "quality": quality.model_dump(), "integrated_status": integrated.status,
                                "missing_visual_domains": integrated.visual.missing,
                                "domain_statuses": {name: getattr(integrated, name).status for name in
                                    ("motion", "interaction", "spatial_storytelling", "composition")},
                                "spatial_status": integrated.spatial_storytelling.status,
                                "spatial_approach": integrated.spatial_storytelling.approach,
                                "direction": response.selected_direction.name,
                                "display_family": system.typography_roles[0].family,
                                "body_family": system.typography_roles[1].family,
                                "accent": next(t.value for t in system.color_tokens if t.role == "accent"),
                                "asset_guidance": system.visual_asset_guidance["recommendation"],
                                "context_feedback": [p.behavior for p in system.interaction_patterns if p.pattern == "context_feedback"],
                                "context_composition": system.layout_tokens.get("context_composition")})
            return {"method": "Starter catalogue in isolated SQLite, no synthetic approvals. Structural checks are diagnostics, not creative quality scores. See the separate provisional review.",
                    "inventory": inventory, "cases": results}
    finally:
        engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = json.dumps(run(), indent=2, ensure_ascii=False) + "\n"
    if args.output:
        args.output.write_text(result, encoding="utf-8")
    else:
        print(result)
