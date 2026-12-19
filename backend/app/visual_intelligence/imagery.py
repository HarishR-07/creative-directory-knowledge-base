"""Art direction and asset metadata without fetching or distributing files."""
from typing import Annotated, Literal

from pydantic import Field, HttpUrl, model_validator

from app.visual_intelligence.contracts import (
    Code, Contract, Domain, DomainDecision, RecordId, Text, VisualPayload, register,
)

Unit = Annotated[float, Field(ge=0, le=1)]
ImageKind = Literal["photography", "illustration", "three-dimensional", "abstract", "product",
                    "editorial", "background", "texture", "data-visualization"]


class Rect(Contract):
    x: Unit
    y: Unit
    width: Annotated[float, Field(gt=0, le=1)]
    height: Annotated[float, Field(gt=0, le=1)]

    @model_validator(mode="after")
    def bounds(self):
        if self.x + self.width > 1.000001 or self.y + self.height > 1.000001:
            raise ValueError("Rectangle exceeds image bounds")
        return self

    def contains(self, other):
        return (self.x <= other.x and self.y <= other.y and
                self.x + self.width + 1e-6 >= other.x + other.width and
                self.y + self.height + 1e-6 >= other.y + other.height)


class Crop(Contract):
    min_width: Annotated[int, Field(strict=True, ge=0, le=10000)]
    aspect_width: Annotated[int, Field(strict=True, ge=1, le=100)]
    aspect_height: Annotated[int, Field(strict=True, ge=1, le=100)]
    region: Rect
    focal: Rect

    @model_validator(mode="after")
    def safe(self):
        if not self.region.contains(self.focal):
            raise ValueError("Crop must preserve the focal region")
        return self


class ImageAsset(Contract):
    reference: HttpUrl
    classification: Literal["reference-only", "licensed", "approved-reusable", "generated", "unknown"]
    width_px: Annotated[int, Field(strict=True, gt=0)] | None = None
    height_px: Annotated[int, Field(strict=True, gt=0)] | None = None
    format: Literal["jpeg", "png", "webp", "avif", "svg", "other", "unknown"] = "unknown"
    bytes: Annotated[int, Field(strict=True, gt=0)] | None = None
    attribution: Literal["required", "not-required", "unknown"] = "unknown"
    attribution_text: Text | None = None

    @model_validator(mode="after")
    def dimensions(self):
        if (self.width_px is None) != (self.height_px is None):
            raise ValueError("Provide both dimensions or neither")
        if self.attribution == "required" and not self.attribution_text:
            raise ValueError("Required attribution needs instructions")
        return self


class ImageAttributes(Contract):
    category: ImageKind
    subject: Text
    decorative: bool
    description_intent: Text
    asset: ImageAsset | None = None
    crops: list[Crop] = Field(default_factory=list)
    budget_bytes: Annotated[int, Field(strict=True, gt=0)] | None = None

    @model_validator(mode="after")
    def crop_order(self):
        widths = [c.min_width for c in self.crops]
        if widths and (widths[0] != 0 or widths != sorted(set(widths))):
            raise ValueError("Crop breakpoints must start at zero and increase")
        return self


class Imagery(VisualPayload):
    domain: Literal[Domain.IMAGERY] = Domain.IMAGERY
    kind: Literal["image"] = "image"
    attributes: ImageAttributes

    def request_issues(self, request):
        if self.attributes.asset and not request.required_permissions:
            return ["Asset selection requires an explicit intended permission scope."]
        return []

    def eligibility_issues(self):
        asset = self.attributes.asset
        if asset and (asset.classification in {"reference-only", "unknown"} or
                      self.rights.state != "verified_permitted" or
                      asset.attribution == "unknown"):
            return ["Asset rights or attribution are unverified. Use a direction without an asset."]
        if asset and asset.width_px:
            for crop in self.attributes.crops:
                actual = crop.region.width * asset.width_px / (crop.region.height * asset.height_px)
                if abs(actual / (crop.aspect_width / crop.aspect_height) - 1) > .05:
                    return ["A crop aspect ratio does not match the recorded asset dimensions."]
        return []

    def required_capabilities(self):
        required = super().required_capabilities()
        if self.attributes.asset:
            required.add("image-assets")
        if len(self.attributes.crops) > 1:
            required.add("responsive-images")
        return required


class ArtAttributes(Contract):
    categories: list[ImageKind] = Field(min_length=1)
    lighting: Literal["natural", "soft", "hard", "studio", "mixed", "not-applicable"]
    perspective: Literal["eye-level", "overhead", "low-angle", "macro", "mixed", "not-applicable"]
    depth: Literal["shallow", "deep", "flat", "mixed"]
    colour_treatment: Text
    background: Text
    sequencing: list[Text] = Field(min_length=1)
    exclusions: list[Text] = Field(default_factory=list)
    palette_id: RecordId | None = None
    layout_id: RecordId | None = None


class ArtDirection(VisualPayload):
    domain: Literal[Domain.ART_DIRECTION] = Domain.ART_DIRECTION
    kind: Literal["art-direction"] = "art-direction"
    attributes: ArtAttributes

    def references(self):
        return [(ref, domain) for ref, domain in ((self.attributes.palette_id, Domain.COLOUR_PALETTE),
            (self.attributes.layout_id, Domain.LAYOUT)) if ref]


class ImageCompositionAttributes(Contract):
    framing: Literal["wide", "medium", "close", "detail", "mixed"]
    subject_placement: Literal["left", "center", "right", "top", "bottom", "variable"]
    negative_space: Literal["left", "right", "top", "bottom", "none", "variable"]
    crops: list[Crop] = Field(min_length=1)

    @model_validator(mode="after")
    def order(self):
        widths = [c.min_width for c in self.crops]
        if widths[0] != 0 or widths != sorted(set(widths)):
            raise ValueError("Crop breakpoints must start at zero and increase")
        return self


class ImageComposition(VisualPayload):
    domain: Literal[Domain.IMAGE_COMPOSITION] = Domain.IMAGE_COMPOSITION
    kind: Literal["image-composition"] = "image-composition"
    attributes: ImageCompositionAttributes


class ImageryResult(Contract):
    schema_version: Literal["art_direction_result.v1"] = "art_direction_result.v1"
    decision: DomainDecision
    limitations: list[str]


class AssetObservation(Contract):
    check: Literal["file-budget", "dimensions", "format"]
    state: Literal["pass", "warning", "unknown"]
    detail: str


def asset_observations(image: Imagery):
    asset, budget = image.attributes.asset, image.attributes.budget_bytes
    return [
        AssetObservation(check="file-budget", state="unknown" if not asset or not asset.bytes or not budget
            else "pass" if asset.bytes <= budget else "warning", detail="Recorded bytes compared with budget."),
        AssetObservation(check="dimensions", state="pass" if asset and asset.width_px else "unknown",
                         detail="Recorded dimensions only; files are not inspected."),
        AssetObservation(check="format", state="unknown" if not asset or asset.format == "unknown" else "pass",
                         detail="Format metadata is not a verified delivery capability."),
    ]


def art_direction(db, request):
    from app.visual_intelligence.service import recommend
    return ImageryResult(decision=recommend(db, Domain.ART_DIRECTION, request, kind="art-direction"),
        limitations=["Art direction describes treatment. No asset is fetched, generated or licensed by this service."])


for domain, kind, schema in ((Domain.IMAGERY, "image", Imagery),
    (Domain.ART_DIRECTION, "art-direction", ArtDirection),
    (Domain.IMAGE_COMPOSITION, "image-composition", ImageComposition)):
    register(domain, kind, schema)
