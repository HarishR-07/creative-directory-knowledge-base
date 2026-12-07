from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class SourceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=240)
    url: HttpUrl | None = None
    source_type: str = Field(default="other", max_length=64)
    usage_notes: str | None = None


class SourceRead(SourceCreate):
    id: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class KnowledgeCreate(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    knowledge_type: str = Field(default="ai_draft", max_length=64)
    category: str = Field(min_length=1, max_length=120)
    summary: str = Field(min_length=1)
    details: str | None = None
    review_status: Literal["draft", "pending_review"] = "pending_review"
    source_id: str | None = None


class KnowledgeRead(KnowledgeCreate):
    id: str
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class KnowledgeUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=300)
    knowledge_type: str | None = Field(default=None, max_length=64)
    category: str | None = Field(default=None, min_length=1, max_length=120)
    summary: str | None = Field(default=None, min_length=1)
    details: str | None = None
    source_id: str | None = None


class ReviewDecision(BaseModel):
    status: Literal["approved", "rejected", "archived"]
    note: str | None = None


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


class IngestionJobRead(BaseModel):
    id: str
    source_id: str | None
    job_type: str
    status: str
    result_data: dict
    created_by: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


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
