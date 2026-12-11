"""Generate a separate, reproducible report for Milestone 14 visual reasoning."""

import hashlib
import json
from itertools import combinations
from pathlib import Path
import sys

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.creative_engine.evaluation import evaluate_real_brand_strategies
from app.db import Base


def _jaccard(left: set, right: set) -> float:
    return round(len(left & right) / len(left | right), 4) if left | right else 1.0


def _signatures(case: dict) -> dict[str, set]:
    system = case["design_system"]
    colors = {f"{item['name']}:{item['value']}" for item in system["color_tokens"]}
    typography = {f"{item['role']}:{item['family']}:{item['weight']}:{item['line_height']}" for item in system["typography_roles"]}
    layout = {f"{key}:{json.dumps(value, sort_keys=True)}" for key, value in system["layout_tokens"].items()}
    components = {f"{item['pattern']}:{item['selection']}" for item in system["component_patterns"]}
    interactions = {f"{item['pattern']}:{item['behavior']}" for item in system["interaction_patterns"]}
    pages = {f"{page['name']}:{page['slug']}" for page in case["pages"]}
    return {"palette": colors, "typography": typography, "layout": layout,
            "components": components, "interaction": interactions, "pages": pages}


def _pairwise(cases: dict) -> dict:
    names = list(cases)
    similarities = {key: [] for key in ("palette", "typography", "layout", "components", "interaction", "pages")}
    exact_pair_counts = {key: 0 for key in similarities}
    for first, second in combinations(names, 2):
        a, b = _signatures(cases[first]), _signatures(cases[second])
        for key in similarities:
            similarities[key].append(_jaccard(a[key], b[key]))
            exact_pair_counts[key] += a[key] == b[key]
    return {
        "pair_count": len(names) * (len(names) - 1) // 2,
        "exactly_identical_pairs": exact_pair_counts,
        "mean_jaccard_similarity": {key: round(sum(values) / len(values), 4) for key, values in similarities.items()},
        "interpretation": "Descriptive similarity only. Shared choices are not scored as defects; input evidence and human review determine appropriateness.",
    }


def main() -> None:
    cases_path = ROOT / "data/benchmarks/real_brand_cases.json"
    baseline_path = ROOT / "data/benchmarks/end_to_end_quality_report.json"
    output_path = ROOT / "data/benchmarks/brand_visual_reasoning_report.json"
    baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
    digest = hashlib.sha256(cases_path.read_bytes()).hexdigest()
    if baseline["input_sha256"] != digest:
        raise SystemExit("Committed M12 baseline input digest does not match current benchmark input.")

    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as db:
            evaluation = evaluate_real_brand_strategies(db)
    finally:
        engine.dispose()

    baseline_cases = baseline["evaluation"]["cases"]
    current_cases = evaluation["cases"]
    shared_ids = sorted(set(baseline_cases) & set(current_cases))
    baseline_architecture = {key: {f"{page['name']}:{page['slug']}" for page in baseline_cases[key]["pages"]} for key in shared_ids}
    current_architecture = {key: {f"{page['name']}:{page['slug']}" for page in current_cases[key]["pages"]} for key in shared_ids}
    architecture_preserved = {key: baseline_architecture[key] == current_architecture[key] for key in shared_ids}
    decisions = [decision for case in current_cases.values() for decision in case["design_system"]["decisions"].values()]
    contrastive_pairs = {}
    for label, first, second in (("linear_vs_jira", "linear", "atlassian-jira"), ("duolingo_vs_coursera", "duolingo", "coursera")):
        left, right = current_cases[first], current_cases[second]
        contrastive_pairs[label] = {
            "case_ids": [first, second],
            "different_strategy_signals": sorted(key for key, signal in left["strategy"].items() if isinstance(signal, dict) and "value" in signal and signal["value"] != right["strategy"][key]["value"]),
            "page_architecture": {
                first: [{"name": page["name"], "slug": page["slug"]} for page in left["blueprint"]["pages"]],
                second: [{"name": page["name"], "slug": page["slug"]} for page in right["blueprint"]["pages"]],
            },
            "palette_jaccard": _jaccard(_signatures(left)["palette"], _signatures(right)["palette"]),
            "typography_jaccard": _jaccard(_signatures(left)["typography"], _signatures(right)["typography"]),
            "interpretation": "Strategy and page differences are structural; shared visual tokens are provisional because neither brief supplies visual identity or personality.",
        }
    report = {
        "report_version": "brand_visual_reasoning.v1",
        "benchmark_version": "real_brand_benchmark.v1",
        "input_file": "data/benchmarks/real_brand_cases.json",
        "input_sha256": digest,
        "baseline_report": "data/benchmarks/end_to_end_quality_report.json",
        "baseline_input_sha256_verified": True,
        "retrieval_state": "fresh disposable SQLite database; no research sources loaded as approved evidence",
        "human_evaluation": {"status": "pending", "reviewer_scores": [], "note": "No reviewer feedback or scores are fabricated. Independent human evaluation remains required."},
        "baseline": {
            "case_count": baseline["evaluation"]["case_count"],
            "passed_cases": baseline["evaluation"]["passed_cases"],
            "distinct_palette_signatures": len({tuple(sorted(_signatures(case)["palette"])) for case in baseline_cases.values()}),
            "distinct_typography_signatures": len({tuple(sorted(_signatures(case)["typography"])) for case in baseline_cases.values()}),
            "pairwise": _pairwise(baseline_cases),
        },
        "current": {
            "case_count": evaluation["case_count"],
            "passed_cases": evaluation["passed_cases"],
            "failed_cases": evaluation["failed_cases"],
            "distinct_palette_signatures": len({tuple(sorted(_signatures(case)["palette"])) for case in current_cases.values()}),
            "distinct_typography_signatures": len({tuple(sorted(_signatures(case)["typography"])) for case in current_cases.values()}),
            "pairwise": _pairwise(current_cases),
            "architecture_match_count_vs_baseline": sum(architecture_preserved.values()),
            "architecture_match_by_case": architecture_preserved,
            "decisions_with_constraints": sum(bool(item.get("constraints_considered")) for item in decisions),
            "decisions_with_alternatives": sum(bool(item.get("alternatives_considered")) for item in decisions),
            "decisions_with_traceability": sum(bool(item.get("source_attributes") or item.get("evidence_ids") or item.get("assumptions")) for item in decisions),
            "approved_evidence_ids_retrieved": sorted({identifier for case in current_cases.values() for identifier in case["design_system"]["validation"]["evidence_ids"]}),
        },
        "contrastive_pairs": contrastive_pairs,
        "cases": {
            key: {
                "input": case["input"], "strategy": case["strategy"],
                "direction": case["selected_direction"],
                "blueprint_architecture": [{
                    "name": page["name"], "slug": page["slug"], "purpose": page["purpose"],
                    "intended_audience": page["intended_audience"], "primary_action": page["primary_action"],
                    "sections": [{key: section[key] for key in ("name", "purpose", "composition", "visual_treatment", "interaction_behavior")}
                                 for section in page["sections"]],
                } for page in case["blueprint"]["pages"]],
                "direction": case["selected_direction"],
                "design_system": case["design_system"], "checks": case["checks"], "passed": case["passed"],
            }
            for key, case in current_cases.items()
        },
        "limitations": [
            "Similarity metrics describe output diversity and do not measure whether a human considers a design appropriate.",
            "The benchmark inputs provide no established brand personality or color identity for these cases; inferred styles remain provisional.",
            "The disposable database contains no approved knowledge records, so this report cannot measure production retrieval quality.",
            "Generated structures do not replace rendered-browser accessibility checks or independent human evaluation.",
        ],
    }
    output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Evaluated {evaluation['case_count']} cases; {evaluation['passed_cases']} passed structural checks.")
    print(f"Distinct palette signatures: {report['current']['distinct_palette_signatures']}; typography signatures: {report['current']['distinct_typography_signatures']}.")
    print(f"Wrote separate report: {output_path}")


if __name__ == "__main__":
    main()
