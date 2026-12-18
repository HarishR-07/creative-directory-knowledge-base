"""Versioned Creative Engine typography integration contracts."""
from typing import Annotated, Literal

from pydantic import Field, StrictBool, model_validator

from app.typography_intelligence.contracts import Contract, RecommendationRequest
from app.typography_intelligence.eligibility import EvaluationOptions, Format
from app.typography_intelligence.policy import RecommendationStatus
from app.typography_intelligence.systems import SystemOptions, SystemRole, SystemDecision


class EngineCapabilities(Contract):
    schema_version: Literal["typography_capabilities.v1"] = "typography_capabilities.v1"
    formats: list[Format] = Field(default_factory=list)
    weights: list[Annotated[int, Field(strict=True, ge=1, le=1000)]] = Field(default_factory=list)
    variable_fonts: StrictBool = False
    scripts: list[Annotated[str, Field(pattern=r"^[A-Z][a-z]{3}$")]] = Field(default_factory=list)
    fluid_sizes: StrictBool = False
    breakpoints: StrictBool = False
    token_output: StrictBool = False
    css_properties: StrictBool = False
    generic_fallbacks: StrictBool = False
    script_fallbacks: StrictBool = False
    relative_units: StrictBool = False
    text_resize: StrictBool = False
    spacing_overrides: StrictBool = False

    @model_validator(mode="after")
    def unique(self):
        for values in (self.formats, self.weights, self.scripts):
            if len(values) != len(set(values)):
                raise ValueError("Duplicate capability values")
        return self


class EngineTypographyRequest(Contract):
    schema_version: Literal["engine_typography_request.v1"] = "engine_typography_request.v1"
    context: RecommendationRequest = Field(default_factory=RecommendationRequest)
    capabilities: EngineCapabilities
    evaluation: EvaluationOptions = Field(default_factory=EvaluationOptions)
    system: SystemOptions = Field(default_factory=SystemOptions)
    output_format: Literal["tokens", "css"] = "tokens"


class TypographyTokens(Contract):
    schema_version: Literal["typography_tokens.v1"] = "typography_tokens.v1"
    system_id: str
    breakpoints: list[int]
    roles: list[SystemRole]


class EngineTypographyResponse(Contract):
    schema_version: Literal["engine_typography_response.v1"] = "engine_typography_response.v1"
    status: RecommendationStatus
    capability_state: Literal["supported_now", "supported_with_limitations", "requires_new_capability"]
    decision: SystemDecision
    tokens: TypographyTokens | None = None
    css: str | None = None
    issues: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def consistent(self):
        if self.status != self.decision.status:
            raise ValueError("Engine and system statuses must agree")
        if self.tokens is not None and self.css is not None:
            raise ValueError("Return one requested output format")
        if self.status != RecommendationStatus.RECOMMENDED and (self.tokens or self.css):
            raise ValueError("Incomplete decisions cannot produce implementation output")
        if self.status == RecommendationStatus.RECOMMENDED and not (self.tokens or self.css):
            raise ValueError("A successful decision requires implementation output")
        return self
