"""Stage A contracts only. References are assertions to be verified by a future reader."""
from typing import Annotated, Literal

from math import log

from pydantic import BaseModel, ConfigDict, Field, StrictBool, model_validator

from app.typography_schemas import Axis, Citation, RecordId, Role, Size, Style
from app.typography_intelligence.policy import (
    AUTHORITATIVE_CLASSES, AUTHORITATIVE_REVIEW_STATE, POLICY_VERSION, EvidenceClass,
    LicenseEligibility, PermissionDimension, PermissionState, RecommendationStatus,
    ReviewState, TechnicalState,
    validate_request_constraints,
)

Text = Annotated[str, Field(min_length=1, max_length=4000)]
Key = Annotated[str, Field(pattern=r"^[a-z][a-z0-9]*(?:[-_.][a-z0-9]+)*$", max_length=100)]
Script = Annotated[str, Field(pattern=r"^[A-Z][a-z]{3}$")]
Language = Annotated[str, Field(pattern=r"^[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})*$")]
Positive = Annotated[float, Field(gt=0, strict=True, allow_inf_nan=False)]
Number = Annotated[float, Field(strict=True, allow_inf_nan=False)]
Weight = Annotated[int, Field(strict=True, ge=1, le=1000)]
Confidence = Literal["unknown", "low", "medium", "high"]
Capability = Literal["weights", "styles", "axes", "coverage", "licensing", "availability"]
RecordKind = Literal["font_family", "pairing", "role", "system", "classification"]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, allow_inf_nan=False)


def distinct(values, label):
    if len(values) != len(set(values)):
        raise ValueError("Duplicate " + label)


class UsageRequirements(Contract):
    commercial: StrictBool | None = None
    self_hosting: StrictBool | None = None
    redistribution: StrictBool | None = None
    modification: StrictBool | None = None


class ResponsiveRequirements(Contract):
    viewport_min_px: Positive | None = None
    viewport_max_px: Positive | None = None
    supports_text_resize: StrictBool = True
    supports_spacing_overrides: StrictBool = True

    @model_validator(mode="after")
    def bounds(self):
        if (self.viewport_min_px is None) != (self.viewport_max_px is None):
            raise ValueError("Provide both viewport bounds or neither")
        if self.viewport_min_px is not None and self.viewport_min_px >= self.viewport_max_px:
            raise ValueError("Viewport bounds must increase")
        return self


class RecommendationRequest(Contract):
    schema_version: Literal["typography_request.v1"] = "typography_request.v1"
    organization_type: Text | None = None
    website_purpose: Text | None = None
    audience: list[Text] = Field(default_factory=list, max_length=30)
    brand_personality: list[Text] = Field(default_factory=list, max_length=20)
    visual_direction: Text | None = None
    required_languages: list[Language] = Field(default_factory=list, max_length=50)
    required_scripts: list[Script] = Field(default_factory=list, max_length=50)
    deployment_context: Text | None = None
    usage: UsageRequirements = Field(default_factory=UsageRequirements)
    responsive: ResponsiveRequirements = Field(default_factory=ResponsiveRequirements)
    accessibility_constraints: list[Text] = Field(default_factory=list, max_length=30)
    preferred_families: list[RecordId] = Field(default_factory=list, max_length=50)
    excluded_families: list[RecordId] = Field(default_factory=list, max_length=50)

    @model_validator(mode="after")
    def consistent(self):
        for field in ("required_languages", "required_scripts", "preferred_families", "excluded_families"):
            distinct(getattr(self, field), field)
        if set(self.preferred_families) & set(self.excluded_families):
            raise ValueError("A family cannot be both preferred and excluded")
        return self


class ApprovedReference(Contract):
    record_id: RecordId
    kind: RecordKind
    review_status: Literal["approved"]


class EvidenceItem(Contract):
    id: Key
    classification: EvidenceClass
    statement: Text
    record_id: RecordId | None = None
    record_kind: RecordKind | None = None
    review_status: ReviewState | None = None
    claim_path: Text | None = None
    asset_key: Key | None = None
    capabilities: list[Capability] = Field(default_factory=list)
    sources: list[Citation] = Field(default_factory=list)
    confidence: Confidence = "unknown"
    limitations: list[Text] = Field(default_factory=list)

    @model_validator(mode="after")
    def provenance(self):
        distinct(self.capabilities, "capabilities")
        if any(v is None for v in (self.record_id, self.record_kind, self.review_status)) and any(
            v is not None for v in (self.record_id, self.record_kind, self.review_status)
        ):
            raise ValueError("Record identity, kind and review status must be supplied together")
        if self.asset_key and not self.record_id:
            raise ValueError("Asset evidence requires its family record")
        if self.capabilities and not self.asset_key:
            raise ValueError("Capability evidence requires an asset key")
        if self.classification in AUTHORITATIVE_CLASSES:
            if self.review_status != AUTHORITATIVE_REVIEW_STATE or not self.sources or not self.claim_path:
                raise ValueError("Authoritative evidence requires an approved record, claim path and sources")
        if self.asset_key and self.record_kind != "font_family":
            raise ValueError("Asset evidence must identify a font family")
        if self.classification == EvidenceClass.VERIFIED_FACT and not any(
            s.checked_on and s.source_kind in {"official_documentation", "official_license",
                                                "published_research", "professional_observation"}
            for s in self.sources
        ):
            raise ValueError("Verified facts require a dated authoritative citation")
        return self


class CoverageClaim(Contract):
    script: Script
    languages: list[Language] = Field(default_factory=list)


class AssetSnapshot(Contract):
    """Claims about one file only, never inherited from its family."""
    key: Key
    kind: Literal["static", "variable"]
    weights: list[Weight] = Field(min_length=1)
    styles: list[Style] = Field(min_length=1)
    axes: list[Axis] = Field(default_factory=list)
    optical_sizing: bool | None = None
    coverage: list[CoverageClaim] = Field(default_factory=list)
    evidence: dict[Capability, list[Key]]

    @model_validator(mode="after")
    def consistent(self):
        distinct(self.weights, "weights")
        distinct(self.styles, "styles")
        distinct([a.tag for a in self.axes], "axis tags")
        distinct([c.script for c in self.coverage], "scripts")
        axis = next((a for a in self.axes if a.tag == "wght"), None)
        if self.kind == "static" and (self.axes or len(self.weights) != 1 or len(self.styles) != 1 or self.optical_sizing is True):
            raise ValueError("Static assets have one weight and style and no variation axes")
        if self.kind == "variable" and not self.axes:
            raise ValueError("Variable assets require documented axes")
        if self.optical_sizing is True and not any(a.tag == "opsz" for a in self.axes):
            raise ValueError("Optical sizing requires an opsz axis")
        if self.optical_sizing is False and any(a.tag == "opsz" for a in self.axes):
            raise ValueError("Optical sizing contradicts the opsz axis")
        if len(self.styles) > 1 and not any(a.tag in {"ital", "slnt"} for a in self.axes):
            raise ValueError("Multiple styles require an italic or slant axis")
        if self.kind == "variable" and not axis and len(self.weights) > 1:
            raise ValueError("Multiple weights require a weight axis")
        if axis and any(not axis.minimum <= w <= axis.maximum for w in self.weights):
            raise ValueError("Named weights must lie within the weight axis")
        required = {"weights", "styles", "availability", "licensing"}
        if self.axes:
            required.add("axes")
        if self.coverage:
            required.add("coverage")
        if any(not self.evidence.get(field) for field in required):
            raise ValueError("Asset capabilities require individual evidence references")
        for ids in self.evidence.values():
            distinct(ids, "capability evidence")
        return self


class LicenseCheck(Contract):
    dimension: PermissionDimension
    state: PermissionState = PermissionState.UNKNOWN
    evidence_ids: list[Key] = Field(default_factory=list)
    restrictions: list[Text] = Field(default_factory=list)
    conditions_satisfied: StrictBool = False

    @model_validator(mode="after")
    def verified(self):
        if self.state != PermissionState.UNKNOWN and not self.evidence_ids:
            raise ValueError("Verified permissions require evidence")
        if self.state == PermissionState.RESTRICTED and not self.restrictions:
            raise ValueError("Restricted permissions require restrictions")
        return self


class AttributionCheck(Contract):
    state: Literal["required", "not_required", "unknown"] = "unknown"
    evidence_ids: list[Key] = Field(default_factory=list)
    instructions: list[Text] = Field(default_factory=list)
    fulfilled: StrictBool = False

    @model_validator(mode="after")
    def verified(self):
        if self.state != "unknown" and not self.evidence_ids:
            raise ValueError("Verified attribution requires evidence")
        if self.state == "required" and not self.instructions:
            raise ValueError("Required attribution needs instructions")
        return self


class LicenseAssessment(Contract):
    eligibility: LicenseEligibility = LicenseEligibility.UNKNOWN
    required_dimensions: list[PermissionDimension] = Field(min_length=1)
    checks: list[LicenseCheck]
    attribution: AttributionCheck = Field(default_factory=AttributionCheck)
    other_restrictions: list[Text] = Field(default_factory=list)
    other_conditions_satisfied: StrictBool = False

    @model_validator(mode="after")
    def consistent(self):
        distinct(self.required_dimensions, "required dimensions")
        distinct([c.dimension for c in self.checks], "permission dimensions")
        checks = {c.dimension: c for c in self.checks}
        if set(checks) != set(PermissionDimension) or PermissionDimension.WEBSITE not in self.required_dimensions:
            raise ValueError("All permission dimensions and website requirement must be represented")
        if self.eligibility == LicenseEligibility.ELIGIBLE:
            if any(checks[d].state != PermissionState.PERMITTED or
                   (checks[d].restrictions and not checks[d].conditions_satisfied)
                   for d in self.required_dimensions):
                raise ValueError("Unknown or restricted permissions cannot establish eligibility")
            if self.attribution.state == "unknown" or (self.attribution.state == "required" and not self.attribution.fulfilled):
                raise ValueError("Attribution obligations must be known and fulfilled")
            if self.other_restrictions and not self.other_conditions_satisfied:
                raise ValueError("Other license conditions must be satisfied")
        return self


class RoleSelection(Contract):
    role: Role
    role_reference: ApprovedReference | None = None
    family: ApprovedReference
    asset: AssetSnapshot
    weight: Weight
    style: Style
    axis_values: dict[str, Number] = Field(default_factory=dict)
    scripts: list[Script] = Field(default_factory=list)
    languages: list[Language] = Field(default_factory=list)
    technical: TechnicalState
    licensing: LicenseAssessment

    @model_validator(mode="after")
    def supported(self):
        if self.family.kind != "font_family":
            raise ValueError("Family reference must identify a font family")
        if self.role_reference and self.role_reference.kind != "role":
            raise ValueError("Role reference must identify a typography role")
        axes = {a.tag: a for a in self.asset.axes}
        weight_axis = axes.get("wght")
        if self.weight not in self.asset.weights and not (weight_axis and weight_axis.minimum <= self.weight <= weight_axis.maximum):
            raise ValueError("Weight is unsupported by this asset")
        if self.style not in self.asset.styles:
            raise ValueError("Style is unsupported by this asset")
        for tag, value in self.axis_values.items():
            if tag not in axes or not axes[tag].minimum <= value <= axes[tag].maximum:
                raise ValueError("Axis value is unsupported by this asset")
            if tag == "wght" and value != self.weight:
                raise ValueError("Weight and weight axis disagree")
        coverage = {c.script for c in self.asset.coverage}
        languages = {lang for c in self.asset.coverage for lang in c.languages}
        if not set(self.scripts) <= coverage or not set(self.languages) <= languages:
            raise ValueError("Script or language is unsupported by this asset")
        return self


class ResponsiveRole(Contract):
    role: Role
    size: Size
    line_height: Positive
    weight: Weight
    letter_spacing_em: Number = 0.0
    measure_ch: Positive | None = None


class ResponsivePlan(Contract):
    system: ApprovedReference | None = None
    scale: Literal["fixed", "modular", "fluid"]
    base_px: Positive
    ratio: Annotated[float, Field(gt=1, le=2)] | None = None
    roles: list[ResponsiveRole] = Field(min_length=1)
    breakpoints_px: list[Positive] = Field(default_factory=list)
    accessibility_notes: list[Text] = Field(min_length=1)

    @model_validator(mode="after")
    def consistent(self):
        if self.system and self.system.kind != "system":
            raise ValueError("Expected a system reference")
        distinct([r.role for r in self.roles], "responsive roles")
        if self.breakpoints_px != sorted(set(self.breakpoints_px)):
            raise ValueError("Breakpoints must strictly increase")
        if (self.scale == "modular") != (self.ratio is not None):
            raise ValueError("Only modular scales require a ratio")
        fluid = any(r.size.min_px != r.size.max_px for r in self.roles)
        if (self.scale == "fluid") != fluid:
            raise ValueError("Fluid sizes must agree with scale type")
        if self.scale == "modular":
            for role in self.roles:
                step = round((log(role.size.min_px) - log(self.base_px)) / log(self.ratio))
                expected = self.base_px * self.ratio ** step if -12 <= step <= 12 else 0
                if not expected or abs(role.size.min_px - expected) > max(0.5, expected * 0.01):
                    raise ValueError("Role sizes must follow the modular scale")
        return self


class Explanation(Contract):
    text: Text
    classification: EvidenceClass
    evidence_ids: list[Key] = Field(default_factory=list)


class TypographyDirection(Contract):
    id: Key
    name: Text
    roles: list[RoleSelection] = Field(min_length=1)
    pairing: ApprovedReference | None = None
    responsive: ResponsivePlan
    explanations: list[Explanation] = Field(min_length=1)
    confidence: Confidence
    limitations: list[Text] = Field(default_factory=list)

    @model_validator(mode="after")
    def role_structure(self):
        distinct([r.role for r in self.roles], "selected roles")
        if not any(r.role in {"display", "hero", "h1"} for r in self.roles) or not any(r.role == "body" for r in self.roles):
            raise ValueError("A direction requires heading and body roles")
        if self.pairing and self.pairing.kind != "pairing":
            raise ValueError("Expected a pairing reference")
        selections = {r.role: r for r in self.roles}
        if {r.role for r in self.responsive.roles} != set(selections):
            raise ValueError("Responsive plan must cover every selected role")
        for role in self.responsive.roles:
            if role.role not in selections or role.weight != selections[role.role].weight:
                raise ValueError("Responsive roles must match selected roles and weights")
        return self


class RecommendationResponse(Contract):
    schema_version: Literal["typography_decision.v1"] = "typography_decision.v1"
    policy_version: Literal["typography-policy.v1"] = POLICY_VERSION
    catalogue_fingerprint: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")] | None = None
    status: RecommendationStatus
    selected: TypographyDirection | None = None
    alternatives: list[TypographyDirection] = Field(default_factory=list)
    evidence: list[EvidenceItem] = Field(default_factory=list)
    confidence: Confidence = "unknown"
    rationale: Text
    limitations: list[Text] = Field(default_factory=list)
    missing_information: list[Text] = Field(default_factory=list)
    reason_codes: list[Key] = Field(default_factory=list)

    @model_validator(mode="after")
    def references_and_status(self):
        if self.status == RecommendationStatus.RECOMMENDED:
            if self.selected is None or not self.catalogue_fingerprint:
                raise ValueError("Recommended status requires a selected direction and catalogue fingerprint")
        elif self.selected or self.alternatives or not self.reason_codes:
            raise ValueError("Non-recommended outcomes require reasons and cannot select directions")
        distinct([e.id for e in self.evidence], "evidence IDs")
        evidence = {e.id: e for e in self.evidence}
        directions = ([self.selected] if self.selected else []) + self.alternatives
        distinct([d.id for d in directions], "direction IDs")
        for direction in directions:
            def proof(ids, record_id, asset_key=None, capability=None, classification=None):
                if not ids:
                    raise ValueError("Evidence references are required")
                for id in ids:
                    item = evidence.get(id)
                    if not item or item.record_id != record_id or item.review_status != ReviewState.APPROVED or item.record_kind != "font_family":
                        raise ValueError("Evidence must reference the approved record")
                    if classification and item.classification != classification:
                        raise ValueError("Evidence classification mismatch")
                    if item.classification not in AUTHORITATIVE_CLASSES:
                        raise ValueError("Evidence must be authoritative")
                    if asset_key and (item.asset_key != asset_key or capability not in item.capabilities):
                        raise ValueError("Evidence must support the specific asset capability")
            for ref in (direction.pairing, direction.responsive.system, *(r.role_reference for r in direction.roles)):
                if ref and not any(e.record_id == ref.record_id and e.record_kind == ref.kind and e.review_status == ReviewState.APPROVED
                                   and e.classification in AUTHORITATIVE_CLASSES for e in self.evidence):
                    raise ValueError("Catalogue reference lacks approved evidence")
            for selection in direction.roles:
                asset = selection.asset
                if selection.technical != TechnicalState.SUITABLE or selection.licensing.eligibility != LicenseEligibility.ELIGIBLE:
                    raise ValueError("Selected assets require technical suitability and license eligibility")
                for capability, ids in asset.evidence.items():
                    proof(ids, selection.family.record_id, asset.key, capability, EvidenceClass.VERIFIED_FACT)
                for check in selection.licensing.checks:
                    if check.state != PermissionState.UNKNOWN:
                        proof(check.evidence_ids, selection.family.record_id, asset.key, "licensing", EvidenceClass.VERIFIED_FACT)
                attribution = selection.licensing.attribution
                if attribution.state != "unknown":
                    proof(attribution.evidence_ids, selection.family.record_id, asset.key, "licensing", EvidenceClass.VERIFIED_FACT)
            for explanation in direction.explanations:
                for id in explanation.evidence_ids:
                    if id not in evidence or evidence[id].classification != explanation.classification:
                        raise ValueError("Explanation evidence classification mismatch")
                if explanation.classification in AUTHORITATIVE_CLASSES and not explanation.evidence_ids:
                    raise ValueError("Authoritative explanations require evidence")
        return self


class RecommendationExchange(Contract):
    """Validate a response against its originating request at a consumer boundary."""
    request: RecommendationRequest
    response: RecommendationResponse

    @model_validator(mode="after")
    def request_constraints(self):
        validate_request_constraints(self.request, self.response)
        return self
