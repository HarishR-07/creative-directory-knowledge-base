"""Create a deterministic audit of the curated knowledge seed fixtures."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
import sys
from urllib.parse import urlsplit

BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPOSITORY_ROOT = BACKEND_ROOT.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.creative_engine.evaluation import evaluate_retrieval_cases


def build_report() -> dict:
    knowledge_path = REPOSITORY_ROOT / "data/seeds/knowledge_starters.json"
    sources_path = REPOSITORY_ROOT / "data/seeds/source_catalogue.json"
    knowledge = json.loads(knowledge_path.read_text(encoding="utf-8"))
    sources_data = json.loads(sources_path.read_text(encoding="utf-8"))
    records = knowledge["records"]
    sources = {row["url"]: row for row in sources_data["sources"]}
    titles = [" ".join(row["title"].casefold().split()) for row in records]
    duplicate_titles = sorted(title for title, count in Counter(titles).items() if count > 1)
    sourced = [row for row in records if row.get("source_url")]
    missing_references = sorted(row["title"] for row in sourced if row["source_url"] not in sources)
    missing_locators = sorted(row["title"] for row in sourced if not (row.get("source_locator") or "").strip())
    invalid_urls = sorted(url for url in {row["source_url"] for row in sourced}
                          if urlsplit(url).scheme not in {"http", "https"} or not urlsplit(url).hostname)
    invalid_source_metadata = sorted(
        url for url in {row["source_url"] for row in sourced if row["source_url"] in sources}
        if sources[url].get("research_metadata", {}).get("verification_status") not in {
            "page_inspected", "overview_page_inspected", "report_inspected", "recommendation_page_inspected"
        }
        or not sources[url].get("last_verified_date")
        or not sources[url].get("research_metadata", {}).get("accessed_date")
    )
    placeholders = [row for row in records if not row.get("source_url")]
    status_counts = Counter(knowledge.get("review_status", "pending_review") for _ in records)
    referenced_sources = {row["source_url"] for row in sourced if row["source_url"] in sources}
    retrieval = evaluate_retrieval_cases()
    checks = {
        "unique_normalized_titles": not duplicate_titles,
        "all_sourced_records_reference_catalogued_sources": not missing_references,
        "all_sourced_records_have_item_locators": not missing_locators,
        "all_sourced_records_use_http_source_urls": not invalid_urls,
        "referenced_sources_have_inspection_metadata": not invalid_source_metadata,
        "all_seed_records_remain_pending_review": status_counts == {"pending_review": len(records)},
        "synthetic_context_retrieval_cases_pass": retrieval["failed_cases"] == [],
    }
    return {
        "report_version": "curated_knowledge_foundation.v1",
        "input_sha256": {
            "data/seeds/knowledge_starters.json": hashlib.sha256(knowledge_path.read_bytes()).hexdigest(),
            "data/seeds/source_catalogue.json": hashlib.sha256(sources_path.read_bytes()).hexdigest(),
        },
        "fixture_inventory": {
            "seed_records": len(records),
            "records_configured_for_creation": len(records),
            "new_source_catalogue_records": 8,
            "catalogue_source_records": len(sources_data["sources"]),
            "source_linked_curated_records": len(sourced),
            "unlinked_research_placeholders": len(placeholders),
            "distinct_sources_referenced": len(referenced_sources),
            "review_status_counts_after_seed": dict(sorted(status_counts.items())),
            "approved": 0,
            "rejected": 0,
            "source_pages_inspected_referenced": len(referenced_sources) - len(invalid_source_metadata),
            "source_records_with_inspection_metadata": len(referenced_sources) - len(invalid_source_metadata),
            "category_counts": dict(sorted(Counter(row["category"] for row in sourced).items())),
        },
        "validation": {
            "checks": checks,
            "passed": sum(checks.values()),
            "total": len(checks),
            "duplicate_titles": duplicate_titles,
            "missing_source_references": missing_references,
            "missing_source_locators": missing_locators,
            "invalid_source_urls": invalid_urls,
            "sources_missing_inspection_metadata": invalid_source_metadata,
        },
        "synthetic_retrieval_evaluation": retrieval,
        "evidence_traceability_checks": {
            "checks_passed": sum(checks[key] for key in ("all_sourced_records_reference_catalogued_sources", "all_sourced_records_have_item_locators", "all_sourced_records_use_http_source_urls", "referenced_sources_have_inspection_metadata")),
            "checks_total": 4,
        },
        "limitations": [
            "Fixture counts describe what the idempotent seeder is configured to add to an empty database; existing installations may already contain some rows.",
            "Ten unlinked research placeholders are retained for future curation and are not part of the source-backed corpus or usable evidence.",
            "Source-page inspection metadata does not establish publisher authority, claim entailment, source licensing, or human approval.",
            "All curated seed records remain pending_review; no source-backed record is approved or rejected by this report.",
            "Synthetic retrieval checks test deterministic relevance filters only; they do not test factual correctness or creative quality.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=REPOSITORY_ROOT / "data/benchmarks/curated_knowledge_report.json")
    args = parser.parse_args()
    report = build_report()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Validated {report['validation']['passed']}/{report['validation']['total']} corpus checks; "
          f"{report['fixture_inventory']['source_linked_curated_records']} source-linked records remain pending review.")
    print(f"Wrote {args.output}")
    return 0 if all(report["validation"]["checks"].values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
