"""Reproducible, read-only benchmark runner for versioned fictional briefs."""
from typing import Annotated, Literal

from pydantic import Field

from app.creative_engine.typography import request_typography
from app.creative_engine.typography_contracts import EngineCapabilities, EngineTypographyRequest
from app.typography_intelligence.contracts import Contract, RecommendationRequest
from app.typography_intelligence.eligibility import EvaluationOptions
from app.typography_intelligence.policy import RecommendationStatus
from app.typography_intelligence.preview import assess


class BenchmarkCase(Contract):
    id: str
    context: RecommendationRequest
    expected_empty: RecommendationStatus
    expected_synthetic: RecommendationStatus
    capability_overrides: dict = Field(default_factory=dict)


class BenchmarkDataset(Contract):
    schema_version: Literal["typography_benchmark.v1"] = "typography_benchmark.v1"
    dataset_version: str
    capabilities: EngineCapabilities
    evaluation: EvaluationOptions
    cases: list[BenchmarkCase] = Field(min_length=1, max_length=100)

    def validate_ids(self):
        if len({c.id for c in self.cases}) != len(self.cases):
            raise ValueError("Duplicate benchmark case IDs")


def run_benchmark(db, dataset: BenchmarkDataset, mode: Literal["empty", "synthetic"]):
    dataset.validate_ids()
    cases, directions = [], set()
    for case in dataset.cases:
        caps = EngineCapabilities.model_validate({**dataset.capabilities.model_dump(), **case.capability_overrides})
        request = EngineTypographyRequest(context=case.context, capabilities=caps, evaluation=dataset.evaluation)
        response = request_typography(db, request)
        assessment = assess(response)
        expected = case.expected_empty if mode == "empty" else case.expected_synthetic
        system = response.decision.system
        if system:
            roles = {r.key: r.font.family.record_id for r in system.roles}
            directions.add((roles.get("h1"), roles.get("body")))
        dimensions = [d.model_dump(mode="json") for d in assessment.dimensions]
        failed = any(c.state == "fail" for d in assessment.dimensions for c in d.checks)
        matches = response.status == expected
        cases.append({
            "case": case.id, "input_context": case.context.model_dump(mode="json"),
            "capability_overrides": case.capability_overrides,
            "expected": expected.value, "actual": response.status.value,
            "validation": "pass" if matches and not failed else "fail",
            "evidence": next(d for d in dimensions if d["name"] == "evidence"),
            "responsive": [v.model_dump(mode="json", exclude={"sizes"}) for v in assessment.viewports],
            "compatibility": next(d for d in dimensions if d["name"] == "engine"),
            "dimensions": dimensions, "limitations": assessment.limitations + response.issues,
            "overall": "pass" if matches and not failed else "fail",
        })
    return {
        "schema_version": "typography_benchmark_report.v1", "dataset_version": dataset.dataset_version,
        "environment": mode, "synthetic_knowledge": mode == "synthetic", "cases": cases,
        "diversity": {"state": "observed" if directions else "unknown", "distinct_directions": len(directions)},
        "overall": "pass" if all(c["overall"] == "pass" for c in cases) else "fail",
    }
