"""Prepare reproducible, anonymised M12-vs-M14 reviewer materials."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import random
import re
import sys

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.creative_engine.evaluation import evaluate_real_brand_strategies
from app.db import Base

SEED = 1515
CRITERIA = [
    "brand_relevance", "visual_distinctiveness", "visual_coherence", "information_architecture",
    "conversion_journey", "trust_credibility", "accessibility", "evidence_justification",
    "implementation_usefulness", "overall_quality",
]
CONTRAST_DIMENSIONS = [
    "positioning", "audience", "conversion_goals", "creative_direction", "homepage_architecture",
    "section_selection", "interaction_patterns", "visual_identity",
]
PAIR_GROUPS = {
    "group_1": ["case-01", "case-02"],
    "group_2": ["case-05", "case-06"],
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_version_mapping(case_ids: list[str], seed: int = SEED) -> dict:
    """Counterbalance A/B by contrastive pair, then randomise order reproducibly."""
    if len(case_ids) != 8 or len(set(case_ids)) != 8:
        raise ValueError("M15 expects the eight unique benchmark cases.")
    rng = random.Random(seed)
    baseline_a_for_group_1 = bool(rng.getrandbits(1))
    assignments: dict[str, dict] = {}
    pairs = [("case-01", "case-02", baseline_a_for_group_1),
             ("case-05", "case-06", not baseline_a_for_group_1)]
    for first, second, baseline_is_a in pairs:
        for case_id in (first, second):
            assignments[case_id] = {
                "A": "M12_baseline" if baseline_is_a else "M14_improved",
                "B": "M14_improved" if baseline_is_a else "M12_baseline",
            }
    remaining = [case_id for case_id in case_ids if case_id not in assignments]
    other_a = ["M12_baseline", "M12_baseline", "M14_improved", "M14_improved"]
    rng.shuffle(other_a)
    for case_id, a_version in zip(remaining, other_a):
        assignments[case_id] = {"A": a_version, "B": "M14_improved" if a_version == "M12_baseline" else "M12_baseline"}

    case_order = list(case_ids)
    rng.shuffle(case_order)
    first_output_labels = ["A"] * 4 + ["B"] * 4
    rng.shuffle(first_output_labels)
    for case_id, first_label in zip(case_order, first_output_labels):
        assignments[case_id]["presentation_order"] = [first_label, "B" if first_label == "A" else "A"]
    counts = {version: sum(item["A"] == version for item in assignments.values()) for version in ("M12_baseline", "M14_improved")}
    if counts != {"M12_baseline": 4, "M14_improved": 4}:
        raise AssertionError("A/B assignment did not counterbalance the two systems.")
    return {"seed": seed, "case_order": case_order, "assignments": assignments}


def _brand_terms(name: str) -> list[str]:
    return sorted({name, *[term for term in re.findall(r"[A-Za-z0-9]+", name) if len(term) > 2]}, key=len, reverse=True)


def _redact(value, company_name: str):
    if isinstance(value, dict):
        return {key: _redact(item, company_name) for key, item in value.items()}
    if isinstance(value, list):
        return [_redact(item, company_name) for item in value]
    if isinstance(value, str):
        for term in _brand_terms(company_name):
            value = re.sub(rf"\b{re.escape(term)}\b", "the business", value, flags=re.IGNORECASE)
        return value
    return value


def _public_brief(baseline_case: dict, company_name: str) -> dict:
    brief = json.loads(json.dumps(baseline_case["input"]))
    brief["brand"]["name"] = "Anonymous business"
    brief["brand"]["website_url"] = None
    return _redact(brief, company_name)


def _blueprint_architecture(blueprint: dict) -> list[dict]:
    return [{
        "name": page["name"], "slug": page["slug"], "purpose": page["purpose"],
        "intended_audience": page["intended_audience"], "primary_action": page["primary_action"],
        "sections": [{key: section[key] for key in ("name", "purpose", "composition", "visual_treatment", "interaction_behavior")}
                     for section in page["sections"]],
    } for page in blueprint["pages"]]


def _scorecard_template(case_ids: list[str]) -> dict:
    cases = {}
    for case_id in case_ids:
        candidates = {
            label: {
                "ratings": {criterion: {"rating": None, "reasoning": ""} for criterion in CRITERIA},
                "strengths": "", "weaknesses": "", "major_design_problems": "",
            }
            for label in ("A", "B")
        }
        cases[case_id] = {"candidates": candidates, "pairwise_preference": None, "pairwise_reasoning": ""}
    contrastive = {}
    for pair_id, pair_cases in PAIR_GROUPS.items():
        contrastive[pair_id] = {
            "case_ids": pair_cases,
            "dimensions": {dimension: {"judgment": None, "reasoning": ""} for dimension in CONTRAST_DIMENSIONS},
            "fit_by_candidate": {label: {"judgment": None, "reasoning": ""} for label in ("A", "B")},
        }
    return {
        "schema_version": "m15_human_scorecard.v1", "submission_status": "pending", "reviewer_id": None,
        "cases": cases, "contrastive_pairs": contrastive,
    }


def _assert_m14_reproduction(current: dict, stored_m14: dict, expected_input: dict) -> None:
    if current["input"] != expected_input:
        raise ValueError("Regenerated M14 input differs from the committed M12 benchmark input.")
    if stored_m14["input"] != expected_input:
        raise ValueError("Committed M14 report input differs from the committed M12 benchmark input.")
    if current["strategy"] != stored_m14["strategy"]:
        raise ValueError("Regenerated strategy does not match the committed M14 report.")
    if current["selected_direction"] != stored_m14["direction"]:
        raise ValueError("Regenerated selected direction does not match the committed M14 report.")
    if current["design_system"] != stored_m14["design_system"]:
        raise ValueError("Regenerated design system does not match the committed M14 report.")
    if _blueprint_architecture(current["blueprint"]) != stored_m14["blueprint_architecture"]:
        raise ValueError("Regenerated blueprint architecture does not match the committed M14 report.")


def prepare(root: Path = ROOT, seed: int = SEED) -> dict:
    cases_path = root / "data/benchmarks/real_brand_cases.json"
    m12_path = root / "data/benchmarks/end_to_end_quality_report.json"
    m14_path = root / "data/benchmarks/brand_visual_reasoning_report.json"
    rubric_path = root / "docs/HUMAN_EVALUATION_RUBRIC.md"
    case_register = json.loads(cases_path.read_text(encoding="utf-8"))["cases"]
    m12_report = json.loads(m12_path.read_text(encoding="utf-8"))
    m14_report = json.loads(m14_path.read_text(encoding="utf-8"))
    input_hash = sha256(cases_path)
    if m12_report["input_sha256"] != input_hash or m14_report["input_sha256"] != input_hash:
        raise ValueError("M12, M14 and current case inputs must have the same SHA-256.")
    ids = [case["id"] for case in case_register]
    if len(ids) != 8 or set(ids) != set(m12_report["evaluation"]["cases"]) or set(ids) != set(m14_report["cases"]):
        raise ValueError("M12, M14 and the case register must contain the same eight cases.")

    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as db:
            current_report = evaluate_real_brand_strategies(db)
    finally:
        engine.dispose()
    if current_report["failed_cases"] or current_report["case_count"] != 8:
        raise ValueError("Current evaluator did not pass all eight structural cases.")

    id_by_case = {f"case-{index:02d}": item["id"] for index, item in enumerate(case_register, 1)}
    mapping = build_version_mapping(list(id_by_case), seed)
    out = root / "data/evaluations/m15"
    packet_dir = out / "reviewer_packet"
    scorecard_dir = out / "scorecards"
    packet_dir.mkdir(parents=True, exist_ok=True)
    scorecard_dir.mkdir(parents=True, exist_ok=True)

    readme = [
        "# Independent comparison packet", "",
        "Thank you for reviewing these anonymised website strategy candidates. Use the enclosed rubric and scorecard template.", "",
        "Each case has two candidates, A and B. Their order can change from case to case. Labels are local to each case; compare both candidates against the same anonymous brief. The production chronology and label mapping are not included here.", "",
        "Read the brief, then inspect both candidates' profile, directions and complete website blueprint. Score each candidate independently before recording a preference. Evaluate the reasoning and practical recommendations, not whether a candidate seems more elaborate.", "",
        "Use 1–5 for each rubric criterion, or N/A when it does not apply. Leave unanswered items blank. Cite a specific field or recommendation in each written explanation. Record strengths, weaknesses and major problems for both candidates. Do not treat missing information as permission to invent business facts.", "",
        "After reviewing all cases, complete the two contrastive forms in the scorecard. Assess whether the paired business strategies differ in meaningful ways beyond names or copy. For each dimension choose same, different, or unclear and explain. Choose a reviewer ID or anonymised ID yourself; do not include identifying personal details unless you choose to.", "",
        "## Contrastive case groups", "",
        "- Group 1: case-01 and case-02. Compare candidate A across both cases, then candidate B across both cases.",
        "- Group 2: case-05 and case-06. Compare candidate A across both cases, then candidate B across both cases.", "",
        "Please review independently. Do not search for company identities or discuss ratings with another reviewer until your scorecard is complete. Return the completed JSON scorecard separately; do not send the evaluator-only files.", "",
        "## Case order", "",
    ]
    for case_label in mapping["case_order"]:
        readme.append(f"- [{case_label}]({case_label}.md)")
    (packet_dir / "README.md").write_text("\n".join(readme) + "\n", encoding="utf-8")
    (packet_dir / "rubric.md").write_text(rubric_path.read_text(encoding="utf-8"), encoding="utf-8")
    template = _scorecard_template(list(id_by_case))
    (packet_dir / "scorecard_template.json").write_text(json.dumps(template, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    m12_cases = m12_report["evaluation"]["cases"]
    for case_label, source_id in id_by_case.items():
        source_case = next(item for item in case_register if item["id"] == source_id)
        _assert_m14_reproduction(current_report["cases"][source_id], m14_report["cases"][source_id], m12_cases[source_id]["input"])
        company_name = source_case["name"]
        lines = [
            f"# {case_label}", "", "## Anonymous business brief", "",
            "```json", json.dumps(_public_brief(m12_cases[source_id], company_name), ensure_ascii=False, indent=2), "```", "",
        ]
        for label in mapping["assignments"][case_label]["presentation_order"]:
            version = mapping["assignments"][case_label][label]
            case_record = m12_cases[source_id] if version == "M12_baseline" else current_report["cases"][source_id]
            generated = {
                "brand_profile": case_record["profile"],
                "creative_directions": case_record["directions"],
                "website_blueprint": case_record["blueprint"],
            }
            generated = _redact(generated, company_name)
            lines.extend([
                f"## Candidate {label}", "",
                "### Generated brand profile", "", "```json", json.dumps(generated["brand_profile"], ensure_ascii=False, indent=2), "```", "",
                "### Generated creative directions", "", "```json", json.dumps(generated["creative_directions"], ensure_ascii=False, indent=2), "```", "",
                "### Generated website blueprint and design system", "", "```json", json.dumps(generated["website_blueprint"], ensure_ascii=False, indent=2), "```", "",
            ])
        (packet_dir / f"{case_label}.md").write_text("\n".join(lines), encoding="utf-8")

    (scorecard_dir / "README.md").write_text(
        "# Scorecard submissions\n\nThis directory contains no reviewer submissions yet. After a reviewer completes the packet, place the returned scorecard here as `submission_<reviewer-id>.json`. Use only a real reviewer-provided identity or anonymised ID. Do not edit the template into a submission or invent responses.\n",
        encoding="utf-8",
    )
    mapping_payload = {
        "mapping_version": "m15_ab_mapping.v1", "seed": seed,
        "version_roles": {"M12_baseline": "data/benchmarks/end_to_end_quality_report.json", "M14_improved": "reproduced at the recorded engine commit and verified against data/benchmarks/brand_visual_reasoning_report.json"},
        "case_ids": id_by_case, **mapping,
    }
    (out / "version_mapping.json").write_text(json.dumps(mapping_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    packet_files = sorted(path for path in packet_dir.iterdir() if path.is_file())
    manifest = {
        "manifest_version": "m15_evaluation_manifest.v1", "status": "prepared_pending_review",
        "benchmark_input": "data/benchmarks/real_brand_cases.json", "benchmark_input_sha256": input_hash,
        "m12_baseline_report": "data/benchmarks/end_to_end_quality_report.json", "m12_baseline_report_sha256": sha256(m12_path),
        "m14_visual_report": "data/benchmarks/brand_visual_reasoning_report.json", "m14_visual_report_sha256": sha256(m14_path),
        "engine_commit": "a406f297e448523426023fbb8a1b8f3839a55a0f", "randomization_seed": seed,
        "m14_full_output_note": "The committed M14 report stores only a blueprint-architecture projection; full profiles, directions, and blueprints are regenerated by the deterministic evaluator at the recorded engine commit and the saved strategy, selected direction, design system, and architecture projection are checked case by case.",
        "counterbalancing": "Each contrastive pair uses a consistent A/B-to-system mapping; the two pairs use opposite mappings; remaining cases are balanced. Four cases present A first and four present B first.",
        "reviewer_packet_files": [{"path": str(path.relative_to(root)).replace("\\", "/"), "sha256": sha256(path)} for path in packet_files],
        "scorecard_template": "data/evaluations/m15/reviewer_packet/scorecard_template.json",
        "evaluator_only_mapping": "data/evaluations/m15/version_mapping.json",
        "evaluator_only_mapping_sha256": sha256(out / "version_mapping.json"),
        "human_submissions_received": 0,
    }
    (out / "evaluation_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Prepared {len(case_register)} anonymised cases; regenerated M14 matched the committed report on all cases.")
    print("Human reviewer submissions: 0 (pending).")
    return manifest


if __name__ == "__main__":
    prepare()
