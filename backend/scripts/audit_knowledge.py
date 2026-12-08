"""Print a read-only local knowledge quality report as JSON or Markdown."""

import argparse
import json
from pathlib import Path
import sys

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.creative_engine.knowledge_quality import build_knowledge_audit
from app.db import SessionLocal, engine


def _markdown(report: dict) -> str:
    if report["database"]["status"] != "available":
        return "# Knowledge quality audit\n\nDatabase inventory unavailable. " + report["database"]["reason"]
    inv = report["inventory"]
    lines = ["# Knowledge quality audit", "", f"As of: {report['database']['as_of']}", "",
             f"Total modeled records: **{inv['total_records']}**", "", "## Entity inventory", "",
             "| Entity | Count |", "|---|---:|"]
    lines.extend(f"| {name} | {count} |" for name, count in inv["entity_counts"].items())
    lines.extend(["", "## Knowledge by review status", "", "| Status | Count |", "|---|---:|"])
    lines.extend(f"| {name} | {count} |" for name, count in inv["knowledge_items"]["by_status"].items())
    provenance = report["provenance"]
    lines.extend(["", "## Provenance and retrieval readiness", "",
                  f"Knowledge items without a valid source link: {provenance['knowledge_missing_or_invalid_source_reference']}.",
                  f"Source records missing metadata by field: {provenance['source_records_missing_metadata']}.",
                  f"Source verifications older than 730 days: {len(provenance['stale_source_verifications_over_730_days'])}.",
                  f"Duplicate/conflict candidates for review: {len(provenance['duplicate_or_conflict_candidates'])}.",
                  f"Approved items: {report['retrieval_readiness']['approved_items']}; approved with minimum text: {report['retrieval_readiness']['approved_items_with_minimum_text']}; approved with quality concerns: {report['retrieval_readiness']['approved_items_with_quality_concerns']}."])
    lines.extend(["", "## Knowledge records by source", "", "| Source ID | Knowledge items |", "|---|---:|"])
    lines.extend(f"| `{row['source_id']}` | {row['knowledge_item_count']} |" for row in inv["knowledge_items"]["by_source"])
    lines.extend(["", "## Topic coverage", "", "| Topic | State | Approved | Sources |", "|---|---|---:|---:|"])
    lines.extend(f"| {topic} | {row['state']} | {row['approved_records']} | {row['distinct_approved_sources']} |" for topic, row in report["coverage"]["topics"].items())
    lines.extend(["", "## Industry coverage", "", "| Industry | State | Approved | Sources |", "|---|---|---:|---:|"])
    lines.extend(f"| {industry} | {row['state']} | {row['approved_records']} | {row['distinct_approved_sources']} |" for industry, row in report["coverage"]["industries"].items())
    lines.extend(["", "## Finding counts", "", f"Critical: {report['quality_findings']['severity_counts']['critical']}; recommended: {report['quality_findings']['severity_counts']['recommended']}; informational: {report['quality_findings']['severity_counts']['informational']}."])
    lines.extend(["", "## Review priorities", "", "Automated triage reflects review state and metadata gaps; it does not score factual correctness.", ""])
    for item in report["review"]["prioritized_records"]:
        lines.append(f"- **{item['priority'].upper()}** `{item['record_id']}` — {item['title']} ({item['review_status']}): {'; '.join(item['reasons'])}")
    for item in report["review"]["prioritized_catalogue_records"]:
        lines.append(f"- **{item['priority'].upper()}** {item['entity_type']} `{item['record_id']}` — {item['title']} ({item['review_status']}): {'; '.join(item['reasons'])}")
    lines.extend(["", "## Limitations", ""])
    lines.extend(f"- {limit}" for limit in report["limitations"])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format", choices=("json", "markdown"), default="markdown")
    args = parser.parse_args()
    if engine.dialect.name == "sqlite":
        database_path = engine.url.database
        if database_path and database_path != ":memory:" and not Path(database_path).exists():
            report = {
                "report_version": "knowledge_quality_audit.v1",
                "database": {"status": "unavailable", "reason": "Configured SQLite file does not exist; audit did not create it.", "read_only": True},
                "inventory": None, "provenance": None, "review": None, "coverage": None, "retrieval_readiness": None,
                "limitations": ["No inventory counts were produced because the configured database file is missing."],
            }
            print(json.dumps(report, indent=2) if args.format == "json" else _markdown(report))
            return 2
    with SessionLocal() as db:
        report = build_knowledge_audit(db)
    print(json.dumps(report, indent=2, ensure_ascii=False) if args.format == "json" else _markdown(report))
    return 0 if report["database"]["status"] == "available" else 2


if __name__ == "__main__":
    raise SystemExit(main())
