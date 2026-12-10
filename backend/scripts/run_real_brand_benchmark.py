import json
from datetime import datetime, timezone
from pathlib import Path
import sys

from sqlalchemy import create_engine

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPOSITORY_ROOT / "backend"))

from app.creative_engine.blueprint import build_website_blueprint
from app.creative_engine.reasoning import generate_creative_directions
from app.creative_engine.schemas import CreativeBriefRequest, WebsiteBlueprintRequest
from app.creative_engine.service import understand_brand
from app.db import Base


def run() -> None:
    benchmark_path = REPOSITORY_ROOT / "data/benchmarks/real_brand_cases.json"
    output_path = REPOSITORY_ROOT / "data/benchmarks/real_brand_outputs.json"
    benchmark = json.loads(benchmark_path.read_text(encoding="utf-8"))
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    results = []
    with engine.begin() as connection:
        from sqlalchemy.orm import Session

        db = Session(bind=connection)
        for case in benchmark["cases"]:
            brand = {key: case[key] for key in (
                "name", "industry", "business_model", "description", "products_services",
                "audience", "positioning", "differentiators", "objectives", "action",
            )}
            brief = CreativeBriefRequest.model_validate({"brand": {
                "name": brand["name"], "industry": brand["industry"],
                "business_model": brand["business_model"],
                "business_description": brand["description"],
                "products_services": brand["products_services"],
                "target_audience": brand["audience"],
                "market_positioning": brand["positioning"],
                "differentiators": brand["differentiators"],
                "objectives": brand["objectives"], "desired_action": brand["action"],
            }})
            profile = understand_brand(brief, db)
            directions = generate_creative_directions(profile, db)
            selected_id = directions.comparison.recommended_direction_id or directions.directions[0].direction_id
            blueprint = build_website_blueprint(WebsiteBlueprintRequest(
                brand=brief.brand,
                brand_profile=profile,
                available_directions=directions.directions,
                selected_direction_id=selected_id,
            ), db)
            results.append({
                "case_id": case["id"], "source_urls": case["sources"],
                "facts_status": case["facts_status"], "input": brief.model_dump(mode="json"),
                "brand_profile": profile.model_dump(mode="json"),
                "directions": directions.model_dump(mode="json"),
                "blueprint": blueprint.model_dump(mode="json"),
            })
        db.close()
    output_path.write_text(json.dumps({
        "benchmark_version": benchmark["benchmark_version"],
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "retrieval_state": "empty disposable SQLite database; research sources are unreviewed and not loaded as evidence",
        "cases": results,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Generated {len(results)} cases: {output_path}")


if __name__ == "__main__":
    run()
