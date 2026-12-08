from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ExistingVisualIdentity(BaseModel):
    model_config = ConfigDict(extra="forbid")

    logo_reference: str | None = Field(default=None, max_length=1000)
    colors: list[str] = Field(default_factory=list, max_length=20)
    notes: str | None = Field(default=None, max_length=4000)


class BrandBrief(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=240)
    website_url: str | None = Field(default=None, max_length=2048)
    business_description: str = Field(min_length=1, max_length=8000)
    products_services: list[str] = Field(default_factory=list, max_length=30)
    target_audience: list[str] = Field(default_factory=list, max_length=30)
    objectives: list[str] = Field(default_factory=list, max_length=20)
    competitors: list[str] = Field(default_factory=list, max_length=20)
    desired_action: str | None = Field(default=None, max_length=1000)
    preferences: list[str] = Field(default_factory=list, max_length=30)
    restrictions: list[str] = Field(default_factory=list, max_length=30)
    existing_visual_identity: ExistingVisualIdentity = Field(default_factory=ExistingVisualIdentity)


class CreativeBriefRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["creative_brief.v1"] = "creative_brief.v1"
    brand: BrandBrief
    locale: str = Field(default="en", min_length=2, max_length=20)


class BrandClaim(BaseModel):
    model_config = ConfigDict(extra="forbid")

    field: str
    value: str | list[str]
    origin: Literal["user_provided", "interpretation", "assumption"]
    user_confirmed: bool = False
    evidence_ids: list[str] = Field(default_factory=list)


class BrandProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    claims: list[BrandClaim]
    missing_information: list[str]
    assumptions: list[str]
