"""Stage C eligibility gates over the Stage B approved snapshot."""
from hashlib import sha256
from typing import Annotated, Literal

from pydantic import Field, StrictBool, model_validator

from app.typography_intelligence.catalogue import RetrievedRecord, AssetLicense
from app.typography_intelligence.contracts import (
    Contract, EvidenceItem, LicenseAssessment, RecommendationRequest, distinct,
)
from app.typography_intelligence.policy import (
    EvidenceClass, LicenseEligibility, PermissionDimension, PermissionState, required_permissions,
)
from app.typography_schemas import FontAsset, FontFamilyPayload, RecordId, Role, Style

Format = Literal["ttf", "otf", "woff", "woff2", "other"]
Number = Annotated[float, Field(allow_inf_nan=False)]


class AxisNeed(Contract):
    tag: Annotated[str, Field(pattern=r"^[A-Za-z0-9]{4}$")]
    minimum: Number
    maximum: Number

    @model_validator(mode="after")
    def bounds(self):
        if self.minimum > self.maximum:
            raise ValueError("Axis bounds must increase")
        return self


class RoleNeed(Contract):
    role: Role
    weight: Annotated[int, Field(strict=True, ge=1, le=1000)] = 400
    style: Style = "normal"
    kind: Literal["static", "variable"] | None = None
    optical_sizing: StrictBool | None = None
    subset: Annotated[str, Field(min_length=1, max_length=200)] | None = None
    asset_version: Annotated[str, Field(min_length=1, max_length=200)] | None = None
    axes: list[AxisNeed] = Field(default_factory=list)

    @model_validator(mode="after")
    def unique_axes(self):
        distinct([a.tag for a in self.axes], "axes")
        if self.kind == "static" and self.axes:
            raise ValueError("Static assets cannot provide variation axes")
        if self.kind == "static" and self.optical_sizing:
            raise ValueError("Static assets cannot provide variable optical sizing")
        if any(a.tag == "wght" and not a.minimum <= self.weight <= a.maximum for a in self.axes):
            raise ValueError("Requested weight must lie within the requested weight axis")
        return self


class UseConfirmation(Contract):
    family_id: RecordId
    asset_key: str
    restrictions_satisfied: StrictBool = False
    attribution_fulfilled: StrictBool = False
    other_conditions_satisfied: StrictBool = False


class EvaluationOptions(Contract):
    heading: RoleNeed = Field(default_factory=lambda: RoleNeed(role="h1"))
    body: RoleNeed = Field(default_factory=lambda: RoleNeed(role="body"))
    supported_formats: list[Format] = Field(default_factory=list)
    deployment: Literal["self_hosted", "hosted_service", "bundled_distribution"] | None = None
    confirmations: list[UseConfirmation] = Field(default_factory=list, max_length=200)
    limit: Annotated[int, Field(strict=True, ge=1, le=50)] = 10

    @model_validator(mode="after")
    def roles(self):
        if self.heading.role not in {"display", "hero", "h1", "h2", "h3", "h4", "h5", "h6"} or self.body.role != "body":
            raise ValueError("Provide a heading role and the body role")
        distinct(self.supported_formats, "formats")
        distinct([(c.family_id, c.asset_key) for c in self.confirmations], "confirmations")
        return self


class Gate(Contract):
    name: str
    state: Literal["pass", "fail", "unknown"]
    reason: str
    evidence_ids: list[str] = Field(default_factory=list)


class LicenseResult(Contract):
    state: LicenseEligibility
    required_dimensions: list[PermissionDimension]
    assessment: LicenseAssessment
    missing: list[str] = Field(default_factory=list)
    self_reported_conditions: bool = False


class Eligibility(Contract):
    family_id: RecordId
    asset_key: str
    role: Role
    requirements: RoleNeed
    outcome: Literal["eligible", "ineligible", "needs_review"]
    technical: Literal["suitable", "unsuitable", "unknown"]
    licensing: LicenseResult
    gates: list[Gate]
    evidence: list[EvidenceItem]
    limitations: list[str]


def _unique_evidence(items):
    return list({item.id: item for item in items}.values())


def _capability(record, asset, index, capability, source_keys=None, target=None):
    """Bind a dated official claim to this file and the covered field."""
    fields = {"weights": "weights", "styles": "styles", "axes": "axes",
              "coverage": "coverage", "availability": "asset_reference"}
    target = target or f"assets.{index}.{fields[capability]}"
    for item in record.evidence:
        if item.classification != EvidenceClass.VERIFIED_FACT or not item.claim_path:
            continue
        if target != item.claim_path and not target.startswith(item.claim_path + "."):
            continue
        if not any(s.checked_on and s.source_kind == "official_documentation" and
                   ((capability == "coverage" and source_keys is not None and s.key in source_keys) or
                    (str(s.url) == str(asset.official_source) and s.key in asset.source_keys and
                     (source_keys is None or s.key in source_keys)))
                   for s in item.sources):
            continue
        key = "cap-" + sha256((item.id + ":" + asset.key + ":" + capability).encode()).hexdigest()
        return item.model_copy(update={"id": key, "asset_key": asset.key, "capabilities": [capability]})
    return None


def _license(record, license, request, options):
    required = set(required_permissions(**request.usage.model_dump()))
    missing = []
    deployment = options.deployment
    declared = (request.deployment_context or "").strip().casefold().replace("-", "_").replace(" ", "_")
    recognized = {"self_hosted", "hosted_service", "bundled_distribution"}
    if declared in recognized:
        if deployment and deployment != declared:
            missing.append("conflicting deployment contexts")
        deployment = declared
    elif declared:
        missing.append("unrecognized deployment context")
    if deployment == "self_hosted":
        required.add(PermissionDimension.SELF_HOSTING)
    if deployment == "bundled_distribution":
        required.add(PermissionDimension.REDISTRIBUTION)
    if request.usage.self_hosting is False and PermissionDimension.SELF_HOSTING in required or (
        request.usage.redistribution is False and PermissionDimension.REDISTRIBUTION in required):
        missing.append("deployment contradicts usage requirements")
    if deployment is None:
        missing.append("deployment context")
    if request.usage.commercial is None:
        missing.append("commercial usage")
    checks = {c.dimension: c for c in license.permissions}
    restricted = any(checks[d].state == PermissionState.RESTRICTED for d in required)
    for dimension in sorted(required, key=str):
        check = checks[dimension]
        if check.state == PermissionState.UNKNOWN:
            missing.append("permission: " + dimension.value)
    confirm = next((c for c in options.confirmations if c.family_id == record.reference.record_id
                    and c.asset_key == license.asset_key), None)
    for dimension in required:
        if checks[dimension].restrictions and not (confirm and confirm.restrictions_satisfied):
            missing.append("restrictions: " + dimension.value)
    if license.attribution.state == "unknown":
        missing.append("attribution terms")
    elif license.attribution.state == "required" and not (confirm and confirm.attribution_fulfilled):
        missing.append("attribution fulfillment")
    if license.other_restrictions and not (confirm and confirm.other_conditions_satisfied):
        missing.append("other license conditions")
    state = (LicenseEligibility.RESTRICTED if restricted else
             LicenseEligibility.UNKNOWN if missing else LicenseEligibility.ELIGIBLE)
    dimensions = sorted(required, key=str)
    assessment = LicenseAssessment(eligibility=state, required_dimensions=dimensions,
        checks=[c.model_copy(update={"conditions_satisfied": bool(confirm and confirm.restrictions_satisfied)})
                for c in license.permissions],
        attribution=license.attribution.model_copy(update={"fulfilled": bool(confirm and confirm.attribution_fulfilled)}),
        other_restrictions=license.other_restrictions,
        other_conditions_satisfied=bool(confirm and confirm.other_conditions_satisfied))
    return LicenseResult(state=state, required_dimensions=dimensions, assessment=assessment, missing=sorted(set(missing)),
        self_reported_conditions=confirm is not None)


def _evaluate_asset(record: RetrievedRecord, asset: FontAsset, license: AssetLicense,
                   need: RoleNeed, request: RecommendationRequest, options: EvaluationOptions) -> Eligibility:
    """Evaluate one catalogue-bound file for one role. Call only with Stage B records."""
    index = next(i for i, a in enumerate(record.payload.assets) if a.key == asset.key)
    asset = record.payload.assets[index]
    if license.asset_key != asset.key:
        raise ValueError("License must belong to the evaluated asset")
    gates, evidence = [], []

    def gate(name, state, reason, proof=None):
        if proof:
            evidence.append(proof)
        gates.append(Gate(name=name, state=state, reason=reason, evidence_ids=[proof.id] if proof else []))

    def capability(name, actual, reason, keys=None, target=None):
        proof = _capability(record, asset, index, name, keys, target)
        if actual is False:
            gate(name, "fail", reason)
        elif actual is None or proof is None:
            gate(name, "unknown", "Documented " + name + " evidence is incomplete")
        else:
            gate(name, "pass", reason, proof)

    if record.reference.record_id in request.excluded_families:
        gate("family", "fail", "Family explicitly excluded")
    axes = {a.tag: a for a in asset.axes}
    weight_axis = axes.get("wght")
    capability("weights", need.weight in asset.weights or bool(weight_axis and weight_axis.minimum <= need.weight <= weight_axis.maximum),
               "Requested weight on this asset")
    capability("styles", need.style in asset.styles, "Requested style on this asset")
    capability("availability", True, "Documented catalogue reference",
               target=f"assets.{index}.asset_reference")
    capability("availability", None if asset.format == "unknown" or not options.supported_formats else
               asset.format in options.supported_formats, "Catalogue reference format matches declared support",
               target=f"assets.{index}.format")
    if need.kind:
        capability("availability", asset.kind == need.kind, "Requested asset kind", target=f"assets.{index}.kind")
    if need.optical_sizing is not None:
        capability("axes" if need.optical_sizing else "styles",
                   None if asset.optical_sizing is None else asset.optical_sizing == need.optical_sizing,
                   "Requested optical sizing", target=f"assets.{index}.optical_sizing")
    if need.subset is not None:
        capability("coverage", None if asset.subset is None else asset.subset == need.subset,
                   "Requested file subset", set(asset.source_keys), f"assets.{index}.subset")
    if need.asset_version is not None:
        capability("availability", None if asset.asset_version is None else asset.asset_version == need.asset_version,
                   "Requested file version", target=f"assets.{index}.asset_version")
    for axis in need.axes:
        actual = axes.get(axis.tag)
        capability("axes", bool(actual and actual.minimum <= axis.minimum and actual.maximum >= axis.maximum),
                   "Requested axis range " + axis.tag)
    def coverage_gate(label, predicate):
        proofs = []
        for i, entry in enumerate(asset.coverage):
            if entry.coverage == "documented" and predicate(entry):
                proof = _capability(record, asset, index, "coverage", set(entry.source_keys),
                                    f"assets.{index}.coverage.{i}")
                if proof:
                    proofs.append(proof)
        gate("coverage", "pass" if proofs else "unknown",
             label if proofs else "Documentation missing for " + label, proofs[0] if proofs else None)

    for script in request.required_scripts:
        coverage_gate("script " + script, lambda c: c.script == script)
    for language in request.required_languages:
        coverage_gate("language " + language, lambda c: language in c.languages)
    if request.accessibility_constraints:
        gate("accessibility", "unknown", "Requested accessibility constraints require separate evaluation")
    technical = ("unsuitable" if any(g.state == "fail" for g in gates) else
                 "unknown" if any(g.state == "unknown" for g in gates) else "suitable")
    licensing = _license(record, license, request, options)
    if licensing.state == LicenseEligibility.RESTRICTED:
        gate("licensing", "fail", "A required permission is restricted")
    elif licensing.state == LicenseEligibility.UNKNOWN:
        gate("licensing", "unknown", "; ".join(licensing.missing))
    else:
        gate("licensing", "pass", "Required recorded permissions and declared conditions satisfied")
    used = {id for check in license.permissions for id in check.evidence_ids} | set(license.attribution.evidence_ids)
    evidence.extend(e for e in record.evidence if e.id in used)
    outcome = ("ineligible" if any(g.state == "fail" for g in gates) else
               "needs_review" if any(g.state == "unknown" for g in gates) else "eligible")
    return Eligibility(family_id=record.reference.record_id, asset_key=asset.key, role=need.role, requirements=need,
        outcome=outcome, technical=technical, licensing=licensing, gates=gates,
        evidence=_unique_evidence(evidence), limitations=record.payload.provenance.limitations)
