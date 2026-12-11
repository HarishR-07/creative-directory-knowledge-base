"""Validate M15 submissions and produce deterministic descriptive summaries."""

from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from prepare_m15_human_evaluation import CONTRAST_DIMENSIONS, CRITERIA, PAIR_GROUPS

CASE_IDS = [f"case-{number:02d}" for number in range(1, 9)]
PREFERENCES = {"A", "B", "Tie", "Cannot Judge"}
PAIR_JUDGMENTS = {"same", "different", "unclear"}


def validate_scorecard(scorecard: dict, expected_case_ids: list[str] = CASE_IDS) -> list[str]:
    errors = []
    if not isinstance(scorecard, dict) or scorecard.get("schema_version") != "m15_human_scorecard.v1":
        return ["Unsupported or missing scorecard schema_version."]
    status = scorecard.get("submission_status")
    if not isinstance(status, str) or status not in {"pending", "submitted"}:
        errors.append("submission_status must be 'pending' or 'submitted'.")
    if status == "pending":
        return errors
    reviewer_id = scorecard.get("reviewer_id")
    if not isinstance(reviewer_id, str) or not reviewer_id.strip():
        errors.append("A submitted scorecard requires a reviewer-provided or anonymised reviewer_id.")
    cases = scorecard.get("cases")
    if not isinstance(cases, dict) or set(cases) != set(expected_case_ids):
        errors.append("Submitted scorecard must contain exactly the expected case IDs.")
        return errors
    for case_id in expected_case_ids:
        case = cases[case_id]
        if not isinstance(case, dict):
            errors.append(f"{case_id}: case response must be an object.")
            continue
        candidates = case.get("candidates", {})
        if not isinstance(candidates, dict):
            errors.append(f"{case_id}: candidates must be an object.")
            continue
        if set(candidates) != {"A", "B"}:
            errors.append(f"{case_id}: candidates must contain A and B.")
            continue
        for label in ("A", "B"):
            candidate = candidates[label]
            if not isinstance(candidate, dict):
                errors.append(f"{case_id}/{label}: candidate response must be an object.")
                continue
            ratings = candidate.get("ratings", {})
            if not isinstance(ratings, dict) or set(ratings) != set(CRITERIA):
                errors.append(f"{case_id}/{label}: ratings must contain every rubric criterion exactly once.")
                continue
            for criterion, response in ratings.items():
                if not isinstance(response, dict):
                    errors.append(f"{case_id}/{label}/{criterion}: response must be an object.")
                    continue
                rating = response.get("rating")
                reasoning = response.get("reasoning", "")
                valid_rating = rating is None or rating == "N/A" or (isinstance(rating, int) and not isinstance(rating, bool) and 1 <= rating <= 5)
                if not valid_rating:
                    errors.append(f"{case_id}/{label}/{criterion}: rating must be an integer 1–5, 'N/A', or null.")
                if not isinstance(reasoning, str):
                    errors.append(f"{case_id}/{label}/{criterion}: reasoning must be text.")
                elif rating is not None and not reasoning.strip():
                    errors.append(f"{case_id}/{label}/{criterion}: provide reasoning for a rating or N/A.")
            for field in ("strengths", "weaknesses", "major_design_problems"):
                if not isinstance(candidate.get(field), str):
                    errors.append(f"{case_id}/{label}: {field} must be text.")
        preference = case.get("pairwise_preference")
        if preference is not None and (not isinstance(preference, str) or preference not in PREFERENCES):
            errors.append(f"{case_id}: pairwise_preference must be A, B, Tie, Cannot Judge, or null.")
        pairwise_reasoning = case.get("pairwise_reasoning", "")
        if not isinstance(pairwise_reasoning, str):
            errors.append(f"{case_id}: pairwise_reasoning must be text.")
        elif preference is not None and not pairwise_reasoning.strip():
            errors.append(f"{case_id}: provide reasoning for the pairwise preference.")

    pairs = scorecard.get("contrastive_pairs")
    if not isinstance(pairs, dict) or set(pairs) != set(PAIR_GROUPS):
        errors.append("Submitted scorecard must include both contrastive pair forms.")
        return errors
    for pair_id in PAIR_GROUPS:
        pair = pairs[pair_id]
        if not isinstance(pair, dict):
            errors.append(f"{pair_id}: contrastive response must be an object.")
            continue
        if pair.get("case_ids") != PAIR_GROUPS[pair_id]:
            errors.append(f"{pair_id}: case_ids do not match the required pair.")
        dimensions = pair.get("dimensions", {})
        if not isinstance(dimensions, dict) or set(dimensions) != set(CONTRAST_DIMENSIONS):
            errors.append(f"{pair_id}: all contrastive dimensions are required.")
            dimensions = dimensions if isinstance(dimensions, dict) else {}
        for dimension, response in dimensions.items():
            judgment = response.get("judgment") if isinstance(response, dict) else []
            if dimension not in CONTRAST_DIMENSIONS or not isinstance(response, dict) or not (judgment is None or isinstance(judgment, str) and judgment in PAIR_JUDGMENTS):
                errors.append(f"{pair_id}/{dimension}: judgment must be same, different, unclear, or null.")
            elif not isinstance(response.get("reasoning", ""), str):
                errors.append(f"{pair_id}/{dimension}: reasoning must be text.")
            elif response.get("judgment") is not None and not response.get("reasoning", "").strip():
                errors.append(f"{pair_id}/{dimension}: provide reasoning for the judgment.")
        fit = pair.get("fit_by_candidate", {})
        if not isinstance(fit, dict) or set(fit) != {"A", "B"}:
            errors.append(f"{pair_id}: fit_by_candidate must contain A and B.")
            fit = fit if isinstance(fit, dict) else {}
        for label, response in fit.items():
            judgment = response.get("judgment") if isinstance(response, dict) else []
            valid_fit = set(PAIR_GROUPS[pair_id]) | {"both", "neither", "cannot_judge"}
            if not isinstance(response, dict) or not (judgment is None or isinstance(judgment, str) and judgment in valid_fit):
                errors.append(f"{pair_id}/{label}: invalid cross-business fit judgment.")
            elif not isinstance(response.get("reasoning", ""), str):
                errors.append(f"{pair_id}/{label}: reasoning must be text.")
            elif response.get("judgment") is not None and not response.get("reasoning", "").strip():
                errors.append(f"{pair_id}/{label}: provide reasoning for the fit judgment.")
    return errors


def _stats(values: list[int], na_count: int = 0, missing_count: int = 0) -> dict:
    distribution = {str(value): values.count(value) for value in range(1, 6)}
    return {
        "n_ratings": len(values), "mean": round(statistics.mean(values), 3) if values else None,
        "median": statistics.median(values) if values else None, "distribution_1_to_5": distribution,
        "n_na": na_count, "n_missing": missing_count,
    }


def _agreement(values_by_reviewer: list[int]) -> dict:
    pairs = [(left, right) for index, left in enumerate(values_by_reviewer) for right in values_by_reviewer[index + 1:]]
    if not pairs:
        return {"status": "insufficient_responses", "reviewer_pairs": 0, "exact_agreement_pairs": 0, "within_one_point_pairs": 0, "range": None}
    return {
        "status": "descriptive_only", "reviewer_pairs": len(pairs),
        "exact_agreement_pairs": sum(left == right for left, right in pairs),
        "within_one_point_pairs": sum(abs(left - right) <= 1 for left, right in pairs),
        "range": max(values_by_reviewer) - min(values_by_reviewer),
    }


def _categorical_agreement(counts: Counter, missing_count: int) -> dict:
    observed = sum(counts.values())
    choices = [choice for choice, count in counts.items() if count]
    return {
        "status": "insufficient_responses" if observed < 2 else "unanimous" if len(choices) == 1 else "disagreement",
        "n_observed": observed, "n_missing": missing_count,
        "n_distinct_choices": len(choices),
    }


def aggregate(scorecards: list[dict], mapping: dict) -> dict:
    submitted = [card for card in scorecards if card.get("submission_status") == "submitted"]
    seen_ids = [card.get("reviewer_id") for card in submitted]
    if len(seen_ids) != len(set(seen_ids)):
        raise ValueError("Duplicate reviewer_id in submitted scorecards.")
    for card in submitted:
        errors = validate_scorecard(card)
        if errors:
            raise ValueError("Invalid submitted scorecard: " + "; ".join(errors))

    systems = ("M12_baseline", "M14_improved")
    values: dict[tuple[str, str, str], list[int]] = {}
    na: Counter = Counter()
    missing: Counter = Counter()
    feedback = []
    paired_differences: dict[tuple[str, str], list[float]] = {}
    preference_counts = {case_id: Counter({choice: 0 for choice in ("A", "B", "Tie", "Cannot Judge")}) for case_id in CASE_IDS}
    preferred_system_counts = Counter({system: 0 for system in systems})
    missing_preferences = Counter()
    agreement_values: dict[tuple[str, str, str], list[int]] = {}

    for card in submitted:
        reviewer_id = card["reviewer_id"].strip()
        for case_id in CASE_IDS:
            case = card["cases"][case_id]
            for label in ("A", "B"):
                system = mapping["assignments"][case_id][label]
                candidate = case["candidates"][label]
                for criterion in CRITERIA:
                    response = candidate["ratings"][criterion]
                    rating = response.get("rating")
                    key = (system, criterion, case_id)
                    if rating is None:
                        missing[key] += 1
                    elif rating == "N/A":
                        na[key] += 1
                    else:
                        values.setdefault(key, []).append(rating)
                        agreement_values.setdefault(key, []).append(rating)
                    if response.get("reasoning", "").strip():
                        feedback.append({"reviewer_id": reviewer_id, "case_id": case_id, "candidate_label": label,
                                         "system": system, "criterion": criterion, "text": response["reasoning"]})
                for field in ("strengths", "weaknesses", "major_design_problems"):
                    if candidate[field].strip():
                        feedback.append({"reviewer_id": reviewer_id, "case_id": case_id, "candidate_label": label,
                                         "system": system, "field": field, "text": candidate[field]})
            preference = case["pairwise_preference"]
            if preference is None:
                missing_preferences[case_id] += 1
            else:
                preference_counts[case_id][preference] += 1
                if preference in {"A", "B"}:
                    preferred_system_counts[mapping["assignments"][case_id][preference]] += 1
                if case["pairwise_reasoning"].strip():
                    feedback.append({"reviewer_id": reviewer_id, "case_id": case_id, "field": "pairwise_reasoning", "text": case["pairwise_reasoning"]})
            for criterion in CRITERIA:
                left_version = mapping["assignments"][case_id]["A"]
                right_version = mapping["assignments"][case_id]["B"]
                left = case["candidates"]["A"]["ratings"][criterion]["rating"]
                right = case["candidates"]["B"]["ratings"][criterion]["rating"]
                if left_version == "M12_baseline":
                    baseline_rating, improved_rating = left, right
                else:
                    baseline_rating, improved_rating = right, left
                if isinstance(baseline_rating, int) and not isinstance(baseline_rating, bool) and isinstance(improved_rating, int) and not isinstance(improved_rating, bool):
                    paired_differences.setdefault((case_id, criterion), []).append(improved_rating - baseline_rating)

    criterion_summary = {}
    for criterion in CRITERIA:
        criterion_summary[criterion] = {}
        for system in systems:
            all_values = [rating for (ver, crit, _), ratings in values.items() if ver == system and crit == criterion for rating in ratings]
            all_na = sum(count for (ver, crit, _), count in na.items() if ver == system and crit == criterion)
            all_missing = sum(count for (ver, crit, _), count in missing.items() if ver == system and crit == criterion)
            criterion_summary[criterion][system] = _stats(all_values, all_na, all_missing)

    per_case = {}
    for case_id in CASE_IDS:
        per_case[case_id] = {"by_system": {}, "paired_m14_minus_m12": {}, "pairwise_preference_counts": dict(preference_counts[case_id]), "pairwise_missing": missing_preferences[case_id], "pairwise_agreement": _categorical_agreement(preference_counts[case_id], missing_preferences[case_id])}
        for system in systems:
            per_case[case_id]["by_system"][system] = {}
            for criterion in CRITERIA:
                key = (system, criterion, case_id)
                data = _stats(values.get(key, []), na[key], missing[key])
                data["agreement"] = _agreement(agreement_values.get(key, []))
                per_case[case_id]["by_system"][system][criterion] = data
        for criterion in CRITERIA:
            diffs = paired_differences.get((case_id, criterion), [])
            per_case[case_id]["paired_m14_minus_m12"][criterion] = {
                "n_complete_pairs": len(diffs), "mean_difference": round(statistics.mean(diffs), 3) if diffs else None,
                "median_difference": statistics.median(diffs) if diffs else None,
            }

    contrastive = {}
    for pair_id, pair_cases in PAIR_GROUPS.items():
        contrastive[pair_id] = {"case_ids": pair_cases, "dimensions": {}, "fit_by_candidate": {}}
        for dimension in CONTRAST_DIMENSIONS:
            counts = Counter({choice: 0 for choice in (*sorted(PAIR_JUDGMENTS), "missing")})
            examples = []
            for card in submitted:
                response = card["contrastive_pairs"][pair_id]["dimensions"][dimension]
                judgment = response["judgment"] or "missing"
                counts[judgment] += 1
                if response.get("reasoning", "").strip():
                    examples.append({"reviewer_id": card["reviewer_id"], "text": response["reasoning"]})
            observed_counts = Counter({choice: counts[choice] for choice in PAIR_JUDGMENTS})
            contrastive[pair_id]["dimensions"][dimension] = {
                "counts": dict(counts), "agreement": _categorical_agreement(observed_counts, counts["missing"]),
                "written_feedback": examples,
            }
        for label in ("A", "B"):
            versions = {mapping["assignments"][case_id][label] for case_id in pair_cases}
            if len(versions) != 1:
                raise ValueError(f"A/B mapping is not consistent within {pair_id} for candidate {label}.")
            counts = Counter({choice: 0 for choice in (*pair_cases, "both", "neither", "cannot_judge", "missing")})
            explanations = []
            for card in submitted:
                response = card["contrastive_pairs"][pair_id]["fit_by_candidate"][label]
                judgment = response["judgment"] or "missing"
                counts[judgment] += 1
                if response.get("reasoning", "").strip():
                    explanations.append({"reviewer_id": card["reviewer_id"], "text": response["reasoning"]})
            observed_counts = Counter({choice: counts[choice] for choice in pair_cases + ["both", "neither", "cannot_judge"]})
            contrastive[pair_id]["fit_by_candidate"][label] = {
                "system": next(iter(versions)), "counts": dict(counts),
                "agreement": _categorical_agreement(observed_counts, counts["missing"]),
                "written_feedback": explanations,
            }

    warnings = ["Small reviewer samples are descriptive only; no statistical significance is calculated."]
    if len(submitted) == 0:
        warnings.insert(0, "No reviewer submissions received; human evaluation is pending.")
    elif len(submitted) < 2:
        warnings.insert(0, "Fewer than two independent reviewer submissions; inter-reviewer agreement cannot be assessed.")
    elif len(submitted) < 5:
        warnings.insert(0, "Fewer than five reviewers; interpret all summaries cautiously and do not generalise.")
    return {
        "report_version": "m15_human_evaluation_report.v1",
        "status": "HUMAN EVALUATION PREPARED — REVIEWER PARTICIPATION PENDING" if not submitted else "review_submissions_received_descriptive_analysis",
        "reviewer_count": len(submitted), "reviewer_ids": seen_ids,
        "scores_by_criterion_and_system": criterion_summary, "per_case": per_case,
        "pairwise_preference_counts_by_case": {case_id: {"counts": dict(preference_counts[case_id]), "missing": missing_preferences[case_id], "agreement": _categorical_agreement(preference_counts[case_id], missing_preferences[case_id])} for case_id in CASE_IDS},
        "pairwise_preference_counts_by_system": dict(preferred_system_counts),
        "contrastive_pairs": contrastive, "written_feedback": feedback,
        "warnings": warnings,
    }


def main() -> None:
    out = ROOT / "data/evaluations/m15"
    mapping = json.loads((out / "version_mapping.json").read_text(encoding="utf-8"))
    cards = []
    for path in sorted((out / "scorecards").glob("submission_*.json")):
        card = json.loads(path.read_text(encoding="utf-8"))
        errors = validate_scorecard(card)
        if errors:
            raise SystemExit(f"Invalid scorecard {path.name}: " + "; ".join(errors))
        if card["submission_status"] == "submitted":
            cards.append(card)
    report = aggregate(cards, mapping)
    report_path = out / "evaluation_report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Valid submissions: {report['reviewer_count']}")
    print(report["status"])


if __name__ == "__main__":
    main()
