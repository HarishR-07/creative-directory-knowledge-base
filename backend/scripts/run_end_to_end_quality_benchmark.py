"""Generate a reproducible structural report for the eight real-brand cases."""

import hashlib
import json
from pathlib import Path
import sys

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPOSITORY_ROOT / "backend"))

from app.creative_engine.evaluation import evaluate_real_brand_strategies
from app.db import Base


def run() -> None:
    cases_path = REPOSITORY_ROOT / "data/benchmarks/real_brand_cases.json"
    output_path = REPOSITORY_ROOT / "data/benchmarks/end_to_end_quality_report.json"
    source_digest = hashlib.sha256(cases_path.read_bytes()).hexdigest()
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        evaluation = evaluate_real_brand_strategies(db)
    engine.dispose()

    report = {
        "report_version": "end_to_end_creative_quality.v1",
        "benchmark_version": "real_brand_benchmark.v1",
        "input_file": "data/benchmarks/real_brand_cases.json",
        "input_sha256": source_digest,
        "retrieval_state": "fresh disposable SQLite database; no research sources loaded as approved evidence",
        "evaluation": evaluation,
    }
    output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Evaluated {evaluation['case_count']} cases; {evaluation['passed_cases']} passed structural checks.")
    print(f"Wrote deterministic report: {output_path}")


if __name__ == "__main__":
    run()
