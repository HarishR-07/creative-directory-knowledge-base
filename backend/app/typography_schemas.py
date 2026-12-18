"""Versioned payload contracts for DesignIntelligenceRecord typography domains.

These schemas validate a single payload. Database reference checks and review
integration belong to the catalogue service introduced in Stage C.
"""

from datetime import date
import json
from math import log
from typing import Annotated, Literal
import unicodedata

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, TypeAdapter, model_validator

Code = Annotated[str, Field(pattern=r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$", max_length=80)]
Text = Annotated[str, Field(min_length=1, max_length=4000)]
RecordId = Annotated[str, Field(pattern=r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")]
Weight = Annotated[int, Field(ge=1, le=1000)]
Number = Annotated[float, Field(allow_inf_nan=False)]
Positive = Annotated[float, Field(gt=0, allow_inf_nan=False)]
Confidence = Literal["unknown", "low", "medium", "high"]
Style = Literal["normal", "italic", "oblique"]
Role = Literal["display", "hero", "h1", "h2", "h3", "h4", "h5", "h6", "body",
               "secondary_body", "navigation", "button", "caption", "metadata", "label", "numbers"]
Basis = Literal["official_documentation", "published_research", "professional_observation",
                "industry_practice", "editorial_judgment", "hypothesis", "ai_draft"]
PermissionState = Literal["verified_permitted", "verified_restricted", "unknown"]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)


def canonical_family_name(value: str) -> str:
    """Comparison key for family identity; preserve the original display spelling."""
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def unique(values, label):
    if len(values) != len(set(values)):
        raise ValueError(f"Duplicate {label}")


class Citation(StrictModel):
    key: Code
    url: HttpUrl
    locator: Text
    source_kind: Literal["official_documentation", "official_license", "published_research",
                         "professional_observation", "other"]
    checked_on: date | None = None


class Claim(StrictModel):
    field_path: Text
    basis: Basis
    confidence: Confidence = "unknown"
    source_keys: list[Code] = Field(default_factory=list)

    @model_validator(mode="after")
    def cited_facts(self):
        unique(self.source_keys, "claim source keys")
        if self.basis not in {"hypothesis", "ai_draft", "editorial_judgment"} and not self.source_keys:
            raise ValueError("Sourced claims require source keys")
        return self


class Provenance(StrictModel):
    basis: Basis
    confidence: Confidence
    sources: list[Citation] = Field(min_length=1)
    claims: list[Claim] = Field(min_length=1)
    limitations: list[Text] = Field(min_length=1)

    @model_validator(mode="after")
    def references(self):
        keys = [source.key for source in self.sources]
        unique(keys, "source keys")
        unique([claim.field_path for claim in self.claims], "claim paths")
        if any(key not in keys for claim in self.claims for key in claim.source_keys):
            raise ValueError("Claim references an unknown source")
        return self


class Permission(StrictModel):
    state: PermissionState = "unknown"
    source_keys: list[Code] = Field(default_factory=list)
    restrictions: list[Text] = Field(default_factory=list)

    @model_validator(mode="after")
    def consistent(self):
        unique(self.source_keys, "permission source keys")
        if self.state != "unknown" and not self.source_keys:
            raise ValueError("Verified permissions require source keys")
        if self.state == "verified_restricted" and not self.restrictions:
            raise ValueError("Restricted permissions require a description")
        return self


class Attribution(StrictModel):
    state: Literal["required", "not_required", "unknown"] = "unknown"
    source_keys: list[Code] = Field(default_factory=list)
    instructions: list[Text] = Field(default_factory=list)

    @model_validator(mode="after")
    def consistent(self):
        if self.state != "unknown" and not self.source_keys:
            raise ValueError("Verified attribution requirements need source keys")
        if self.state == "required" and not self.instructions:
            raise ValueError("Required attribution needs instructions")
        return self


class LicenseMetadata(StrictModel):
    name: Text | None = None
    license_url: HttpUrl | None = None
    website: Permission = Field(default_factory=Permission)
    commercial_website: Permission = Field(default_factory=Permission)
    self_hosting: Permission = Field(default_factory=Permission)
    redistribution: Permission = Field(default_factory=Permission)
    modification: Permission = Field(default_factory=Permission)
    attribution: Attribution = Field(default_factory=Attribution)
    other_restrictions: list[Text] = Field(default_factory=list)

    @model_validator(mode="after")
    def consistent(self):
        permissions = (self.website, self.commercial_website, self.self_hosting, self.redistribution, self.modification)
        if any(p.state != "unknown" for p in permissions) or self.attribution.state != "unknown":
            if not self.name or not self.license_url:
                raise ValueError("Verified license terms require a license name and authoritative URL")
        return self


class ScriptCoverage(StrictModel):
    script: Annotated[str, Field(pattern=r"^[A-Z][a-z]{3}$")]
    subset: Text | None = None
    languages: list[Annotated[str, Field(pattern=r"^[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})*$")]] = Field(default_factory=list)
    coverage: Literal["documented", "partial", "unknown"] = "unknown"
    source_keys: list[Code] = Field(default_factory=list)

    @model_validator(mode="after")
    def consistent(self):
        unique(self.languages, "language tags")
        if self.coverage != "unknown" and not self.source_keys:
            raise ValueError("Documented or partial coverage requires a source")
        return self


class Axis(StrictModel):
    tag: Annotated[str, Field(pattern=r"^[A-Za-z0-9]{4}$")]
    minimum: Number
    default: Number | None = None
    maximum: Number

    @model_validator(mode="after")
    def ordered(self):
        if self.minimum >= self.maximum or (self.default is not None and not self.minimum <= self.default <= self.maximum):
            raise ValueError("Axis bounds must contain the default and have a nonzero range")
        if self.tag == "wght" and not 1 <= self.minimum <= self.maximum <= 1000:
            raise ValueError("Weight axis must be within 1–1000")
        return self


class FontAsset(StrictModel):
    key: Code
    asset_reference: Text
    asset_version: Text | None = None
    official_source: HttpUrl
    format: Literal["ttf", "otf", "woff", "woff2", "other", "unknown"]
    kind: Literal["static", "variable"]
    weights: list[Weight] = Field(min_length=1)
    styles: list[Style] = Field(min_length=1)
    axes: list[Axis] = Field(default_factory=list)
    optical_sizing: bool | None = None
    subset: Text | None = None
    coverage: list[ScriptCoverage] = Field(default_factory=list)
    licensing: LicenseMetadata
    source_keys: list[Code] = Field(min_length=1)

    @model_validator(mode="after")
    def consistent(self):
        unique(self.weights, "weights")
        unique(self.styles, "styles")
        unique([axis.tag for axis in self.axes], "axis tags")
        if self.kind == "static" and (self.axes or len(self.weights) != 1 or len(self.styles) != 1):
            raise ValueError("A static asset has one weight and style and no variation axes")
        if self.kind == "static" and self.optical_sizing is True:
            raise ValueError("A static asset cannot provide a variable optical sizing axis")
        if self.kind == "variable" and not self.axes:
            raise ValueError("A variable asset requires axes")
        if len(self.styles) > 1 and not any(axis.tag in {"ital", "slnt"} for axis in self.axes):
            raise ValueError("Multiple styles in one asset require an italic or slant axis")
        weight_axis = next((axis for axis in self.axes if axis.tag == "wght"), None)
        if weight_axis and any(not weight_axis.minimum <= weight <= weight_axis.maximum for weight in self.weights):
            raise ValueError("Named weights must lie within the weight axis")
        if self.kind == "variable" and not weight_axis and len(self.weights) != 1:
            raise ValueError("Multiple weights require a weight axis")
        if self.kind == "variable" and self.optical_sizing is True and not any(a.tag == "opsz" for a in self.axes):
            raise ValueError("Variable optical sizing requires an opsz axis")
        if self.optical_sizing is False and any(a.tag == "opsz" for a in self.axes):
            raise ValueError("An opsz axis contradicts disabled optical sizing")
        return self


class Characteristic(StrictModel):
    dimension: Literal["formality", "personality", "density", "construction", "contrast",
                       "proportions", "x_height", "distinctiveness", "display_suitability", "text_suitability"]
    value: Text
    basis: Literal["documented", "editorial_judgment", "hypothesis"]
    source_keys: list[Code] = Field(default_factory=list)

    @model_validator(mode="after")
    def documented(self):
        if self.basis == "documented" and not self.source_keys:
            raise ValueError("Documented characteristics require source keys")
        return self


class PreviewSamples(StrictModel):
    heading: Text
    body: Text
    navigation: Text
    button: Text
    numbers: Text
    mode: Literal["generic_fallback", "asset_reference"] = "generic_fallback"
    asset_key: Code | None = None
    weight: Weight | None = None
    style: Style | None = None

    @model_validator(mode="after")
    def selection(self):
        if self.mode == "asset_reference" and not (self.asset_key and self.weight and self.style):
            raise ValueError("Asset previews require an asset, weight and style")
        if self.mode == "generic_fallback" and any(v is not None for v in (self.asset_key, self.weight, self.style)):
            raise ValueError("Generic previews cannot claim an asset selection")
        return self


class TypographyBase(StrictModel):
    schema_version: Literal["typography.v1"]
    kind: str
    summary: Text
    provenance: Provenance

    @model_validator(mode="after")
    def source_keys_exist(self):
        known = {source.key for source in self.provenance.sources}
        def visit(value):
            if isinstance(value, dict):
                for key, item in value.items():
                    if key == "source_keys" and any(k not in known for k in item):
                        raise ValueError("Unknown source key")
                    visit(item)
            elif isinstance(value, list):
                for item in value:
                    visit(item)
        data = self.model_dump()
        visit(data)
        for claim in self.provenance.claims:
            value = data
            try:
                for part in claim.field_path.split("."):
                    value = value[int(part)] if isinstance(value, list) and part.isdigit() else value[part]
            except (KeyError, IndexError, TypeError, ValueError):
                raise ValueError("Claim path does not identify a payload field") from None
            if claim.field_path.startswith("provenance") or value is None:
                raise ValueError("Claim path must identify a populated content field")
        return self


class FontFamilyPayload(TypographyBase):
    kind: Literal["font_family"]
    canonical_name: Text
    aliases: list[Text] = Field(default_factory=list)
    foundry: Text | None = None
    designers: list[Text] = Field(default_factory=list)
    family_version: Text | None = None
    classifications: list[Code] = Field(min_length=1)
    intended_usage: list[Code] = Field(min_length=1)
    characteristics: list[Characteristic] = Field(default_factory=list)
    family_coverage: list[ScriptCoverage] = Field(default_factory=list)
    assets: list[FontAsset] = Field(min_length=1)
    licensing: LicenseMetadata
    preview: PreviewSamples | None = None

    @model_validator(mode="after")
    def identity_and_assets(self):
        unique(self.classifications, "classifications")
        unique(self.intended_usage, "intended usages")
        unique([canonical_family_name(name) for name in [self.canonical_name, *self.aliases]], "family names")
        unique([asset.key for asset in self.assets], "asset keys")
        citations = {source.key: source for source in self.provenance.sources}
        for asset in self.assets:
            if not any(citations[key].url == asset.official_source and
                       citations[key].source_kind == "official_documentation" for key in asset.source_keys):
                raise ValueError("Asset source must match a cited official documentation reference")
        for licensing in [self.licensing, *(asset.licensing for asset in self.assets)]:
            permissions = [licensing.website, licensing.commercial_website, licensing.self_hosting,
                           licensing.redistribution, licensing.modification, licensing.attribution]
            for permission in permissions:
                if permission.state == "unknown":
                    continue
                if not any(citations[key].source_kind in {"official_license", "official_documentation"} and
                           citations[key].checked_on and citations[key].url == licensing.license_url
                           for key in permission.source_keys):
                    raise ValueError("Verified license terms require a dated authoritative license citation")
        if self.preview and self.preview.mode == "asset_reference":
            asset = next((a for a in self.assets if a.key == self.preview.asset_key), None)
            if asset is None or self.preview.style not in asset.styles:
                raise ValueError("Preview must reference an available asset and style")
            axis = next((a for a in asset.axes if a.tag == "wght"), None)
            if self.preview.weight not in asset.weights and not (
                axis and axis.minimum <= self.preview.weight <= axis.maximum
            ):
                raise ValueError("Preview weight is unavailable in the selected asset")
        return self


class ClassificationPayload(TypographyBase):
    kind: Literal["classification"]
    code: Code
    label: Text
    parent_code: Code | None = None
    classification_axis: Literal["form", "usage", "construction", "other"]

    @model_validator(mode="after")
    def no_self_parent(self):
        if self.code == self.parent_code:
            raise ValueError("A classification cannot parent itself")
        return self


class PairingMember(StrictModel):
    family_id: RecordId
    roles: list[Role] = Field(min_length=1)

    @model_validator(mode="after")
    def unique_roles(self):
        unique(self.roles, "member roles")
        return self


class PairingPayload(TypographyBase):
    kind: Literal["pairing"]
    primary: PairingMember
    secondary: PairingMember
    additional: list[PairingMember] = Field(default_factory=list)
    compatibility_rationale: Text
    contrast_characteristics: list[Text] = Field(min_length=1)
    suitable_contexts: list[Code] = Field(min_length=1)
    judgment_basis: Literal["editorial_judgment", "published_research", "hypothesis"]

    @model_validator(mode="after")
    def distinct_families(self):
        unique([member.family_id for member in [self.primary, self.secondary, *self.additional]], "pairing families")
        if self.judgment_basis == "published_research" and not any(
            source.source_kind == "published_research" for source in self.provenance.sources
        ):
            raise ValueError("Research-based pairings require a published research citation")
        return self


class Size(StrictModel):
    min_px: Positive
    max_px: Positive
    min_viewport_px: Positive | None = None
    max_viewport_px: Positive | None = None

    @model_validator(mode="after")
    def ordered(self):
        if self.min_px > self.max_px:
            raise ValueError("Minimum size exceeds maximum")
        if (self.min_viewport_px is None) != (self.max_viewport_px is None):
            raise ValueError("Both viewport bounds are required")
        if self.min_viewport_px is not None and self.min_viewport_px >= self.max_viewport_px:
            raise ValueError("Viewport bounds must increase")
        if self.min_px != self.max_px and self.min_viewport_px is None:
            raise ValueError("Fluid sizes require viewport bounds")
        return self


class RoleStyle(StrictModel):
    role: Role
    family_id: RecordId | None = None
    weight: Weight
    style: Style = "normal"
    size: Size
    line_height: Positive
    letter_spacing_em: Number = 0.0
    measure_ch: Positive | None = None


class RolePayload(TypographyBase):
    kind: Literal["role"]
    style: RoleStyle
    usage_notes: list[Text] = Field(min_length=1)


class SystemPayload(TypographyBase):
    kind: Literal["system"]
    scale: Literal["fixed", "modular", "fluid"]
    base_px: Positive
    ratio: Annotated[float, Field(gt=1, le=2, allow_inf_nan=False)] | None = None
    roles: list[RoleStyle] = Field(min_length=1)
    intended_contexts: list[Code] = Field(min_length=1)
    accessibility_notes: list[Text] = Field(min_length=1)

    @model_validator(mode="after")
    def scale_constraints(self):
        unique([role.role for role in self.roles], "system roles")
        if self.scale == "modular" and self.ratio is None:
            raise ValueError("A modular scale requires a ratio")
        if self.scale == "modular" and self.ratio is not None:
            for role in self.roles:
                if role.size.min_px != role.size.max_px:
                    raise ValueError("Modular roles must use fixed scale steps")
                step = round((log(role.size.min_px) - log(self.base_px)) / log(self.ratio))
                expected = self.base_px * self.ratio ** step if -12 <= step <= 12 else 0
                if not expected or abs(role.size.min_px - expected) > max(0.5, expected * 0.01):
                    raise ValueError("Role size does not match a modular scale step")
        if self.scale != "modular" and self.ratio is not None:
            raise ValueError("Only modular scales have a ratio")
        if self.scale == "fixed" and any(r.size.min_px != r.size.max_px for r in self.roles):
            raise ValueError("Fixed systems cannot contain fluid sizes")
        if self.scale == "fluid" and not any(r.size.min_px != r.size.max_px for r in self.roles):
            raise ValueError("Fluid systems require at least one fluid role")
        return self


TypographyPayload = Annotated[
    FontFamilyPayload | ClassificationPayload | PairingPayload | RolePayload | SystemPayload,
    Field(discriminator="kind"),
]
TYPOGRAPHY_ADAPTER = TypeAdapter(TypographyPayload)
TYPOGRAPHY_DOMAINS = {
    "font_family": "typography_font_family",
    "classification": "typography_classification",
    "pairing": "typography_pairing",
    "role": "typography_role",
    "system": "typography_system",
}


def record_data_projection(payload: TypographyPayload) -> dict:
    """Project the typed payload into the evidence envelope expected by M16."""
    primary = payload.provenance.sources[0]
    return {
        **payload.model_dump(mode="json"),
        "evidence_type": payload.provenance.basis,
        "limitations": "; ".join(payload.provenance.limitations),
        "source_urls": [str(source.url) for source in payload.provenance.sources],
        "source_locator": primary.locator,
    }


def parse_record_data(data: dict) -> TypographyPayload:
    """Read the M16 evidence envelope and validate its derived fields."""
    envelope = {"evidence_type", "limitations", "source_urls", "source_locator"}
    payload = TYPOGRAPHY_ADAPTER.validate_json(json.dumps({k: v for k, v in data.items() if k not in envelope}))
    projected = record_data_projection(payload)
    if any(data.get(key) != projected[key] for key in envelope):
        raise ValueError("Typography evidence envelope does not match its payload")
    return payload
