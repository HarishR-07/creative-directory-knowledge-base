"""Versioned M20 recommendation response contract."""
from typing import Literal

from pydantic import Field, model_validator

from app.visual_intelligence.contracts import Candidate, Contract, Domain


class M20Recommendation(Contract):
    schema_version: Literal["m20_recommendation.v1"] = "m20_recommendation.v1"
    domain: Domain
    status: Literal["recommended", "insufficient_approved_knowledge", "no_eligible_candidates",
                    "insufficient_request_context", "policy_restricted", "capability_limited"]
    selected: Candidate | None = None
    alternatives: list[Candidate] = Field(default_factory=list)
    approach: Literal["use_3d", "prefer_2d", "recommend_interaction", "recommend_motion", "compose"]
    alternative_text: str | None = None
    reasons: list[str] = Field(min_length=1)
    accessibility: list[str] = Field(default_factory=list)
    performance: list[str] = Field(default_factory=list)
    responsive: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def status_matches_candidate(self):
        if (self.status == "recommended") != (self.selected is not None):
            raise ValueError("Only recommended results can select knowledge")
        if self.status != "recommended" and self.alternatives:
            raise ValueError("Incomplete results cannot include alternatives")
        return self
