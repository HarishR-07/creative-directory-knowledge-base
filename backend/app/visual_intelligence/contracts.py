"""Framework-independent M19 contracts and domain registry."""
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, SerializeAsAny, model_validator


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, allow_inf_nan=False)


Code = Annotated[str, Field(pattern=r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$", max_length=80)]
Text = Annotated[str, Field(min_length=1, max_length=4000)]
RecordId = Annotated[str, Field(pattern=r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")]


class Domain(StrEnum):
    COLOUR = "colour"
    COLOUR_PALETTE = "colour_palette"
    COLOUR_SEMANTICS = "colour_semantics"
    LAYOUT = "layout"
    COMPOSITION = "composition"
    SPACING = "spacing_system"
    HIERARCHY = "visual_hierarchy"
    IMAGERY = "imagery"
    ART_DIRECTION = "art_direction"
    IMAGE_COMPOSITION = "image_composition"
    COMPONENT = "component_pattern"
    INTERFACE = "interface_pattern"
    DIRECTION = "visual_direction"
    MOTION = "motion"
    INTERACTION = "interaction"
    SPATIAL_STORYTELLING = "spatial_storytelling"
    EXPERIENCE_COMPOSITION = "experience_composition"


DOMAIN_MEANINGS = {
    Domain.COLOUR: "Colour relationship and theory principles",
    Domain.COLOUR_PALETTE: "Concrete colour values and theme palettes",
    Domain.COLOUR_SEMANTICS: "Semantic roles and state mappings",
    Domain.LAYOUT: "Reusable spatial layout families and rules",
    Domain.COMPOSITION: "Grouping, balance and focal relationships",
    Domain.SPACING: "Spacing scales and measure tokens",
    Domain.HIERARCHY: "Content priority and reading order",
    Domain.IMAGERY: "Image category and asset metadata",
    Domain.ART_DIRECTION: "Coherent treatment and sequencing intent",
    Domain.IMAGE_COMPOSITION: "Framing, focal regions and crop constraints",
    Domain.COMPONENT: "Semantic component types and content slots",
    Domain.INTERFACE: "Interaction patterns and state transitions",
    Domain.DIRECTION: "Cross-domain direction references and intent",
    Domain.MOTION: "Purposeful temporal behaviour and motion guidance",
    Domain.INTERACTION: "Functional user intent, states and responses",
    Domain.SPATIAL_STORYTELLING: "Contextual 3D and spatial storytelling decisions",
    Domain.EXPERIENCE_COMPOSITION: "Ordered, coherent experience narrative beats",
}

Status = Literal["recommended", "insufficient_approved_knowledge", "no_eligible_candidates",
                 "insufficient_request_context", "policy_restricted", "capability_limited"]
Confidence = Literal["unknown", "low", "medium", "high"]
Basis = Literal["verified_fact", "approved_knowledge", "design_heuristic", "contextual_judgment", "unknown"]
Permission = Literal["verified_permitted", "verified_restricted", "unknown"]


class Citation(Contract):
    key: Code
    url: HttpUrl
    locator: Text
    checked_on: str | None = None
    source_kind: Literal["official_specification", "official_documentation", "official_license",
                         "published_research", "professional_observation", "other"]

    @model_validator(mode="after")
    def date_valid(self):
        if self.checked_on:
            from datetime import date
            date.fromisoformat(self.checked_on)
        return self


class Claim(Contract):
    path: Text
    basis: Basis
    source_keys: list[Code] = Field(default_factory=list)
    confidence: Confidence = "unknown"

    @model_validator(mode="after")
    def sourced(self):
        if self.basis in {"verified_fact", "approved_knowledge"} and not self.source_keys:
            raise ValueError("Factual claims require citations")
        return self


class Provenance(Contract):
    sources: list[Citation] = Field(min_length=1)
    claims: list[Claim] = Field(min_length=1)
    limitations: list[Text] = Field(min_length=1)
    confidence: Confidence = "unknown"

    @model_validator(mode="after")
    def references(self):
        keys = {s.key: s for s in self.sources}
        if len(keys) != len(self.sources) or len({c.path for c in self.claims}) != len(self.claims):
            raise ValueError("Duplicate citation or claim")
        for claim in self.claims:
            if not set(claim.source_keys) <= keys.keys():
                raise ValueError("Unknown citation")
            if claim.basis == "verified_fact" and not any(
                keys[k].checked_on and keys[k].source_kind in {
                    "official_specification", "official_documentation", "official_license",
                    "published_research", "professional_observation"} for k in claim.source_keys
            ):
                raise ValueError("Verified facts require dated authoritative citations")
        return self


class Context(Contract):
    business_category: Text | None = None
    business_description: Text | None = None
    purpose: Text | None = None
    audience: list[Text] = Field(default_factory=list, max_length=30)
    personality: list[Text] = Field(default_factory=list, max_length=20)
    content: list[Code] = Field(default_factory=list, max_length=30)
    primary_conversion: Text | None = None
    content_density: Literal["low", "medium", "high"] | None = None
    product_complexity: Literal["low", "medium", "high"] | None = None
    restrictions: list[Text] = Field(default_factory=list, max_length=30)


class CapabilitySet(Contract):
    schema_version: Literal["visual_capabilities.v1"] = "visual_capabilities.v1"
    supported: list[Code] = Field(default_factory=list)


class VisualRequest(Contract):
    schema_version: Literal["visual_request.v1"] = "visual_request.v1"
    context: Context
    capabilities: CapabilitySet = Field(default_factory=CapabilitySet)
    required_permissions: list[Code] = Field(default_factory=list)
    limit: Annotated[int, Field(strict=True, ge=1, le=10)] = 3


class Suitability(Contract):
    categories: list[Code] = Field(default_factory=list)
    purposes: list[Code] = Field(default_factory=list)
    audiences: list[Code] = Field(default_factory=list)
    personalities: list[Code] = Field(default_factory=list)
    content: list[Code] = Field(default_factory=list)
    conversions: list[Code] = Field(default_factory=list)
    density: list[Code] = Field(default_factory=list)
    complexity: list[Code] = Field(default_factory=list)
    exclusions: list[Code] = Field(default_factory=list)


class Constraints(Contract):
    capabilities: list[Code] = Field(default_factory=list)
    accessibility: list[Text] = Field(default_factory=list)
    performance: list[Text] = Field(default_factory=list)


class Rights(Contract):
    state: Permission = "unknown"
    permissions: list[Code] = Field(default_factory=list)
    source_keys: list[Code] = Field(default_factory=list)
    restrictions: list[Text] = Field(default_factory=list)

    @model_validator(mode="after")
    def verified(self):
        if self.state != "unknown" and not self.source_keys:
            raise ValueError("Verified rights require citations")
        if self.state == "verified_restricted" and not self.restrictions:
            raise ValueError("Restricted rights require conditions")
        return self


class VisualPayload(Contract):
    schema_version: Literal["visual_knowledge.v1"] = "visual_knowledge.v1"
    domain: Domain
    kind: Code
    name: Annotated[str, Field(min_length=1, max_length=240)]
    summary: Text
    intended_use: list[Code] = Field(min_length=1)
    suitability: Suitability
    constraints: Constraints = Field(default_factory=Constraints)
    rights: Rights = Field(default_factory=Rights)
    provenance: Provenance

    def references(self) -> list[tuple[str, Domain]]:
        return []

    def eligibility_issues(self) -> list[str]:
        return []

    def required_capabilities(self) -> set[str]:
        return set(self.constraints.capabilities)

    def request_issues(self, request) -> list[str]:
        return []

    def validate_link(self, target: "VisualPayload"):
        if target.kind == "principle":
            raise ValueError("References require a concrete typed record")

    @model_validator(mode="after")
    def evidence_paths(self):
        data = self.model_dump(mode="json")
        keys = {s.key for s in self.provenance.sources}
        if not set(self.rights.source_keys) <= keys:
            raise ValueError("Unknown rights citation")
        if self.rights.state != "unknown" and not any(
            s.key in self.rights.source_keys and s.source_kind == "official_license" and s.checked_on
            for s in self.provenance.sources
        ):
            raise ValueError("Verified rights require dated license terms")
        for claim in self.provenance.claims:
            value = data
            try:
                for part in claim.path.split("."):
                    value = value[int(part)] if isinstance(value, list) and part.isdigit() else value[part]
            except (KeyError, IndexError, TypeError):
                raise ValueError("Claim path does not identify a field") from None
            if claim.path.startswith("provenance") or value is None:
                raise ValueError("Claim must identify content")
        return self


class PrincipleAttributes(Contract):
    technique: Code
    rules: list[Text] = Field(min_length=1)
    limitations: list[Text] = Field(default_factory=list)


class PrinciplePayload(VisualPayload):
    kind: Literal["principle"] = "principle"
    attributes: PrincipleAttributes


SCHEMAS: dict[tuple[Domain, str], type[VisualPayload]] = {
    (domain, "principle"): PrinciplePayload for domain in Domain
}


def register(domain: Domain, kind: str, schema: type[VisualPayload]):
    key = (domain, kind)
    if key in SCHEMAS:
        raise ValueError("Duplicate visual schema registration")
    SCHEMAS[key] = schema


def parse_payload(data: dict) -> VisualPayload:
    try:
        domain = Domain(data["domain"])
        key = (domain, data["kind"])
        if key not in SCHEMAS and domain in {Domain.MOTION, Domain.INTERACTION,
                                             Domain.SPATIAL_STORYTELLING, Domain.EXPERIENCE_COMPOSITION}:
            from app.m20 import contracts as _m20_contracts  # noqa: F401
        schema = SCHEMAS[key]
    except (KeyError, ValueError, TypeError):
        raise ValueError("Unknown visual domain or kind") from None
    return schema.model_validate(data)


class Evidence(Contract):
    id: str
    record_id: RecordId
    path: str
    basis: Basis
    sources: list[Citation]
    confidence: Confidence


class ScorePart(Contract):
    dimension: str
    matched: list[str]
    unknown: bool


class Candidate(Contract):
    record_id: RecordId
    review_status: Literal["approved"] = "approved"
    payload: SerializeAsAny[VisualPayload]
    evidence: list[Evidence]
    score: list[ScorePart]
    limitations: list[str]


class DomainDecision(Contract):
    schema_version: Literal["visual_domain_decision.v1"] = "visual_domain_decision.v1"
    domain: Domain
    status: Status
    selected: Candidate | None = None
    alternatives: list[Candidate] = Field(default_factory=list)
    reasons: list[Text] = Field(min_length=1)
    missing: list[Text] = Field(default_factory=list)

    @model_validator(mode="after")
    def consistent(self):
        if (self.status == "recommended") != (self.selected is not None):
            raise ValueError("Only recommended decisions may select a candidate")
        if self.status != "recommended" and self.alternatives:
            raise ValueError("Incomplete decisions cannot offer alternatives")
        for candidate in ([self.selected] if self.selected else []) + self.alternatives:
            if candidate.payload.domain != self.domain:
                raise ValueError("Candidate domain mismatch")
        return self
