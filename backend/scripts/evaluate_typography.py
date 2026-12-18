"""Run the M18 benchmark against an immutable database or isolated synthetic fixtures."""
import argparse
import json
from pathlib import Path
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.typography_intelligence.benchmark import BenchmarkDataset, run_benchmark


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--database", type=Path, help="Read-only SQLite database; expects empty approved catalogue")
    group.add_argument("--synthetic", action="store_true", help="Use disposable synthetic approvals")
    args = parser.parse_args()
    dataset = BenchmarkDataset.model_validate_json((ROOT / "tests/fixtures/typography_benchmark.v1.json").read_text(encoding="utf-8-sig"))
    if args.synthetic:
        sys.path.insert(0, str(ROOT / "tests"))
        from typography_benchmark_fixtures import synthetic_catalogue
        engine, db = synthetic_catalogue()
    else:
        uri = args.database.resolve().as_uri() + "?mode=ro&immutable=1"
        engine = create_engine("sqlite://", creator=lambda: sqlite3.connect(uri, uri=True))
        db = Session(engine)
    try:
        report = run_benchmark(db, dataset, "synthetic" if args.synthetic else "empty")
        print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
        return 0 if report["overall"] == "pass" else 1
    finally:
        db.close()
        engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
