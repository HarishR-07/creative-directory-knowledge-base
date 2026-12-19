"""M18/M19 and M20 coordination request and response contracts."""
from typing import Literal

from pydantic import Field

from app.m20.contracts import M20Request
from app.m20.recommendation_contracts import M20Recommendation
from app.visual_intelligence.contracts import Code, Contract
from app.visual_intelligence.direction import DirectionRequest, DirectionResult


class IntegratedExperienceRequest(Contract):
    schema_version: Literal["integrated_experience_request.v1"] = "integrated_experience_request.v1"
    visual: DirectionRequest
    experience: M20Request


class CrossDomainCheck(Contract):
    rule: Code
    state: Literal["pass", "conflict", "unknown"]
    basis: Literal["objective", "design_heuristic", "human_review"]
    explanation: str


class IntegratedExperienceResult(Contract):
    schema_version: Literal["integrated_experience_result.v1"] = "integrated_experience_result.v1"
    status: Literal["recommended", "insufficient_approved_knowledge", "no_eligible_candidates",
                    "insufficient_request_context", "policy_restricted", "capability_limited"]
    visual: DirectionResult
    motion: M20Recommendation
    interaction: M20Recommendation
    spatial_storytelling: M20Recommendation
    composition: M20Recommendation
    checks: list[CrossDomainCheck] = Field(default_factory=list)
    conflicts: list[str] = Field(default_factory=list)
