import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CASES = ROOT / "data/benchmarks/real_brand_cases.json"
OUTPUTS = ROOT / "data/benchmarks/real_brand_outputs.json"
PACKET = ROOT / "docs/REAL_WORLD_BRAND_REVIEW_PACKET.md"
SCORECARD = ROOT / "data/benchmarks/human_scores.json"
CRITERIA = [
    "Brand specificity", "Business-model understanding", "Audience relevance",
    "Direction distinctiveness", "Visual-system coherence", "Page architecture relevance",
    "Section usefulness", "Evidence grounding and factual reliability",
    "Implementation practicality", "Motion/3D appropriateness",
]


def compact(value):
    return json.dumps(value, ensure_ascii=False, indent=2)


def main():
    cases = json.loads(CASES.read_text(encoding="utf-8"))["cases"]
    output = json.loads(OUTPUTS.read_text(encoding="utf-8"))
    generated = {case["case_id"]: case for case in output["cases"]}
    lines = [
        "# Independent Human Review Packet",
        "",
        "## Instructions",
        "",
        "Score the anonymous strategy first. Do not look at the answer key until both reviewers have submitted and locked their independent ratings. Do not infer a company identity from the label. Rate only the displayed output against the supplied anonymous brief. Use 1, 3, or 5 anchors in `docs/REAL_WORLD_BRAND_BENCHMARK.md`; 2 and 4 are intermediate judgments.",
        "",
        "For every criterion, give a score and a short reason that quotes a specific recommendation or field. Record generic, contradictory, unsupported, or unnecessary advice. ‘Insufficient information’ should reduce confidence, not invite invented facts. Complete the paired comparison form after scoring both cases separately. A difference in wording or company name alone is not strategic differentiation.",
        "",
        "Each section shows the brief followed by the full generated profile, directions, and blueprint. Company names and source list are withheld until the answer key. Inputs and outputs are otherwise unedited.",
        "",
        "## Anonymous cases",
        "",
    ]
    answer_key = ["## Sealed answer key — open after independent scoring", ""]
    scorecard = {"status": "pending_independent_review", "reviewers": [], "cases": {}}
    for number, source_case in enumerate(cases, start=1):
        record = generated[source_case["id"]]
        label = f"Case {number:02d}"
        lines.extend([
            f"### {label}", "", "#### Anonymous brief", "",
            "```json", compact(record["input"]) , "```", "",
            "#### Generated brand profile", "", "```json",
            compact(record["brand_profile"]), "```", "",
            "#### Generated creative directions", "", "```json",
            compact(record["directions"]), "```", "",
            "#### Generated website blueprint", "", "```json",
            compact(record["blueprint"]), "```", "",
            "#### Reviewer scoring", "",
            "Reviewer ID: __________  Date: __________  Confidence: __________", "",
            "| Criterion | Score (1–5) | Evidence-based explanation / output example |", "|---|---:|---|",
        ])
        for criterion in CRITERIA:
            lines.append(f"| {criterion} | Pending |  |")
        lines.extend(["", "Generic or inappropriate recommendations: ____________________", "", "Unsupported claims or assumptions: ____________________", "", "Important missing information: ____________________", "", "Reviewer disagreements to resolve later: ____________________", "", "---", ""])
        answer_key.append(f"- {label}: {source_case['name']} — {source_case['industry']}. Sources: " + "; ".join(source_case["sources"]))
        scorecard["cases"][label] = {
            "benchmark_case_id": source_case["id"],
            "reviewer_scores": {criterion: {"score": None, "explanation": None} for criterion in CRITERIA},
            "status": "pending",
        }
    lines.extend(["## Contrastive comparison forms", ""])
    for pair_name, first, second in [
        ("Team software", "Case 01", "Case 02"),
        ("Education technology", "Case 05", "Case 06"),
    ]:
        lines.extend([
            f"### {pair_name}: {first} vs {second}", "",
            "| Dimension | Same (explain) / Different (cite structural difference) / Unclear |", "|---|---|",
        ])
        for dimension in ["Positioning", "Audience", "Conversion goal", "Creative direction", "Homepage architecture", "Section selection", "Interaction patterns", "Visual identity"]:
            lines.append(f"| {dimension} |  |")
        lines.extend(["", "Do differences change user tasks or structure, beyond names and copy? ____________________", "", "Which strategy fits its anonymous brief better, and why? ____________________", "", "---", ""])
    lines.extend(answer_key)
    lines.extend(["", "## Evaluation status", "", "No independent human scores have been entered. Complete the packet and record real reviewer IDs (or explicitly anonymized IDs), scores, explanations, and disagreements in `data/benchmarks/human_scores.json`. Do not fill in values on a reviewer's behalf.", ""])
    PACKET.write_text("\n".join(lines), encoding="utf-8")
    SCORECARD.write_text(json.dumps(scorecard, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote reviewer packet for {len(cases)} cases and blank scorecard")


if __name__ == "__main__":
    main()
