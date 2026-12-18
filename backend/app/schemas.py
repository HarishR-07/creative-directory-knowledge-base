from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, StringConstraints

from app.knowledge_taxonomy import EVIDENCE_CLASSIFICATIONS

EvidenceClassification = Literal[
    "standard_or_regulation", "technical_fact", "research_finding", "design_pattern",
    "case_observation", "expert_recommendation", "hypothesis",
]
VALID_EVIDENCE_CLASSIFICATIONS = frozenset(EVIDENCE_CLASSIFICATIONS)


class SourceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=240)
    url: HttpUrl | None = None
    source_type: str = Field(default="other", max_length=64)
    usage_notes: str | None = Field(default=None, max_length=4000)
    license: str | None = Field(default=None, max_length=120)
    repository_revision: str | None = Field(default=None, max_length=64)
    last_verified_date: date | None = None
    research_metadata: dict = Field(default_factory=dict)


class SourceRead(SourceCreate):
    id: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class KnowledgeCreate(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    knowledge_type: str = Field(default="ai_draft", max_length=64)
    category: str = Field(min_length=1, max_length=120)
    summary: str = Field(min_length=1, max_length=8000)
    details: str | None = Field(default=None, max_length=50000)
    evidence_classification: EvidenceClassification | None = None
    source_locator: str | None = Field(default=None, max_length=500)
    review_status: Literal["draft", "pending_review"] = "pending_review"
    source_id: str | None = None


class KnowledgeRead(KnowledgeCreate):
    id: str
    created_at: datetime
    updated_at: datetime
    review_status: Literal["draft", "pending_review", "approved", "rejected", "research_required", "archived"]
    model_config = ConfigDict(from_attributes=True)


class KnowledgeUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=300)
    knowledge_type: str | None = Field(default=None, max_length=64)
    category: str | None = Field(default=None, min_length=1, max_length=120)
    summary: str | None = Field(default=None, min_length=1, max_length=8000)
    details: str | None = Field(default=None, max_length=50000)
    evidence_classification: EvidenceClassification | None = None
    source_locator: str | None = Field(default=None, max_length=500)
    source_id: str | None = None


class ReviewDecision(BaseModel):
    status: Literal["pending_review", "approved", "rejected", "research_required", "archived"]
    note: str = Field(default="", max_length=4000)
    source_inspected: bool = False
    claim_supported: bool = False
    classification_appropriate: bool = False
    limitations_accurate: bool = False


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=1, max_length=1024)


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int


class ManualIngestionCreate(BaseModel):
    source_id: str
    title: str = Field(min_length=1, max_length=300)
    category: str = Field(min_length=1, max_length=120)
    summary: str = Field(min_length=1, max_length=8000)
    extracted_text: str = Field(min_length=1, max_length=50000)
    evidence_classification: EvidenceClassification | None = None
    source_locator: str | None = Field(default=None, max_length=500)


class IngestionJobRead(BaseModel):
    id: str
    source_id: str | None
    job_type: str
    status: str
    result_data: dict
    created_by: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


FacetValue = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=180)]


class KnowledgeFacetUpdate(BaseModel):
    industry: list[FacetValue] = Field(default_factory=list, max_length=30)
    business_model: list[FacetValue] = Field(default_factory=list, max_length=30)
    audience: list[FacetValue] = Field(default_factory=list, max_length=30)
    task: list[FacetValue] = Field(default_factory=list, max_length=30)
    technology: list[FacetValue] = Field(default_factory=list, max_length=30)
    tag: list[FacetValue] = Field(default_factory=list, max_length=30)


class KnowledgeSearchHit(BaseModel):
    item: KnowledgeRead
    score: float
    match_type: Literal["keyword", "semantic", "hybrid"]


class KnowledgeSearchResponse(BaseModel):
    retrieval_mode: Literal["keyword", "semantic", "hybrid"]
    results: list[KnowledgeSearchHit]


class EmbeddingGenerationResult(BaseModel):
    knowledge_item_id: str
    chunks: int
    provider: str
    model: str
    dimensions: int | None = None
    already_current: bool


class KnowledgeImportRequest(BaseModel):
    items: list[KnowledgeCreate] = Field(min_length=1, max_length=500)


class ImportIssue(BaseModel):
    row: int
    message: str


class ImportResult(BaseModel):
    imported: int
    skipped: int
    issues: list[ImportIssue]


class ContrastRequest(BaseModel):
    foreground: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")
    background: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")


class ContrastResponse(BaseModel):
    foreground: str
    background: str
    ratio: float
