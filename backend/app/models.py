from datetime import date, datetime, timezone
from uuid import uuid4

from sqlalchemy import Date, DateTime, Float, ForeignKey, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.retrieval.types import VectorData


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Source(Base):
    __tablename__ = "sources"
    __table_args__ = (UniqueConstraint("name", name="uq_sources_name"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(240), index=True)
    url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    source_type: Mapped[str] = mapped_column(String(64), default="other")
    usage_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    license: Mapped[str | None] = mapped_column(String(120), nullable=True)
    repository_revision: Mapped[str | None] = mapped_column(String(64), nullable=True)
    last_verified_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    research_metadata: Mapped[dict | None] = mapped_column(JSON, default=dict, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    knowledge_items: Mapped[list["KnowledgeItem"]] = relationship(back_populates="source")


class KnowledgeItem(Base):
    __tablename__ = "knowledge_items"
    __table_args__ = (UniqueConstraint("normalized_title", name="uq_knowledge_normalized_title"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    title: Mapped[str] = mapped_column(String(300), index=True)
    normalized_title: Mapped[str] = mapped_column(String(300), index=True)
    knowledge_type: Mapped[str] = mapped_column(String(64), default="ai_draft")
    category: Mapped[str] = mapped_column(String(120), index=True)
    summary: Mapped[str] = mapped_column(Text)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
    evidence_classification: Mapped[str | None] = mapped_column(String(40), nullable=True, index=True)
    source_locator: Mapped[str | None] = mapped_column(String(500), nullable=True)
    review_status: Mapped[str] = mapped_column(String(32), default="pending_review", index=True)
    source_id: Mapped[str | None] = mapped_column(ForeignKey("sources.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
    source: Mapped[Source | None] = relationship(back_populates="knowledge_items")
    reviews: Mapped[list["ReviewHistory"]] = relationship(back_populates="knowledge_item", cascade="all, delete-orphan")
    facets: Mapped[list["KnowledgeFacet"]] = relationship(back_populates="knowledge_item", cascade="all, delete-orphan")
    chunks: Mapped[list["KnowledgeChunk"]] = relationship(back_populates="knowledge_item", cascade="all, delete-orphan")


class KnowledgeFacet(Base):
    __tablename__ = "knowledge_facets"
    __table_args__ = (
        UniqueConstraint("knowledge_item_id", "facet_type", "normalized_value", name="uq_knowledge_facet_value"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    knowledge_item_id: Mapped[str] = mapped_column(ForeignKey("knowledge_items.id", ondelete="CASCADE"), index=True)
    facet_type: Mapped[str] = mapped_column(String(32), index=True)
    value: Mapped[str] = mapped_column(String(180))
    normalized_value: Mapped[str] = mapped_column(String(180), index=True)
    knowledge_item: Mapped[KnowledgeItem] = relationship(back_populates="facets")


class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"
    __table_args__ = (UniqueConstraint("knowledge_item_id", "chunk_index", name="uq_knowledge_chunk_position"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    knowledge_item_id: Mapped[str] = mapped_column(ForeignKey("knowledge_items.id", ondelete="CASCADE"), index=True)
    chunk_index: Mapped[int] = mapped_column()
    content: Mapped[str] = mapped_column(Text)
    content_hash: Mapped[str] = mapped_column(String(64), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    knowledge_item: Mapped[KnowledgeItem] = relationship(back_populates="chunks")
    embeddings: Mapped[list["KnowledgeEmbedding"]] = relationship(back_populates="chunk", cascade="all, delete-orphan")


class KnowledgeEmbedding(Base):
    __tablename__ = "embeddings"
    __table_args__ = (
        UniqueConstraint("knowledge_chunk_id", "provider_name", "model_name", name="uq_embedding_chunk_provider_model"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    knowledge_chunk_id: Mapped[str] = mapped_column(ForeignKey("knowledge_chunks.id", ondelete="CASCADE"), index=True)
    provider_name: Mapped[str] = mapped_column(String(80), index=True)
    model_name: Mapped[str] = mapped_column(String(160), index=True)
    dimensions: Mapped[int] = mapped_column()
    vector_data: Mapped[list[float]] = mapped_column(VectorData())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    chunk: Mapped[KnowledgeChunk] = relationship(back_populates="embeddings")


class ReviewHistory(Base):
    __tablename__ = "review_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    knowledge_item_id: Mapped[str] = mapped_column(ForeignKey("knowledge_items.id", ondelete="CASCADE"), index=True)
    previous_status: Mapped[str] = mapped_column(String(32))
    new_status: Mapped[str] = mapped_column(String(32))
    actor: Mapped[str] = mapped_column(String(120))
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    knowledge_item: Mapped[KnowledgeItem] = relationship(back_populates="reviews")


class SourceVersion(Base):
    __tablename__ = "source_versions"
    __table_args__ = (UniqueConstraint("source_id", "content_hash", name="uq_source_version_hash"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    source_id: Mapped[str] = mapped_column(ForeignKey("sources.id", ondelete="CASCADE"), index=True)
    original_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    content_type: Mapped[str] = mapped_column(String(120), default="text/plain")
    extraction_method: Mapped[str] = mapped_column(String(80), default="admin_supplied_text")
    content_hash: Mapped[str] = mapped_column(String(64), index=True)
    extracted_text: Mapped[str] = mapped_column(Text)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class IngestionJob(Base):
    __tablename__ = "ingestion_jobs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    source_id: Mapped[str | None] = mapped_column(ForeignKey("sources.id", ondelete="SET NULL"), nullable=True, index=True)
    job_type: Mapped[str] = mapped_column(String(64), default="manual_text")
    status: Mapped[str] = mapped_column(String(32), default="completed", index=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), unique=True, nullable=True)
    result_data: Mapped[dict] = mapped_column(JSON, default=dict)
    created_by: Mapped[str] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    actor: Mapped[str] = mapped_column(String(120), index=True)
    action: Mapped[str] = mapped_column(String(100), index=True)
    entity_type: Mapped[str] = mapped_column(String(80), index=True)
    entity_id: Mapped[str] = mapped_column(String(36), index=True)
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class Technology(Base):
    __tablename__ = "technologies"
    __table_args__ = (UniqueConstraint("name", name="uq_technologies_name"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(160), index=True)
    category: Mapped[str] = mapped_column(String(100), index=True)
    official_documentation_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    review_status: Mapped[str] = mapped_column(String(32), default="pending_research", index=True)
    source_id: Mapped[str | None] = mapped_column(ForeignKey("sources.id", ondelete="SET NULL"), nullable=True)
    research_data: Mapped[dict | None] = mapped_column(JSON, default=dict, nullable=True)


class IndustryProfile(Base):
    __tablename__ = "industry_profiles"
    __table_args__ = (
        UniqueConstraint("name", name="uq_industry_profiles_name"),
        UniqueConstraint("slug", name="uq_industry_profiles_slug"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(160), index=True)
    slug: Mapped[str] = mapped_column(String(180), index=True)
    review_status: Mapped[str] = mapped_column(String(32), default="pending_research", index=True)
    profile_data: Mapped[dict] = mapped_column(JSON, default=dict)


class DesignIntelligenceRecord(Base):
    __tablename__ = "design_intelligence_records"
    __table_args__ = (UniqueConstraint("domain", "normalized_title", name="uq_design_record_domain_title"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    domain: Mapped[str] = mapped_column(String(80), index=True)
    title: Mapped[str] = mapped_column(String(240))
    normalized_title: Mapped[str] = mapped_column(String(240))
    record_data: Mapped[dict] = mapped_column(JSON, default=dict)
    review_status: Mapped[str] = mapped_column(String(32), default="pending_research", index=True)
    source_id: Mapped[str | None] = mapped_column(ForeignKey("sources.id", ondelete="SET NULL"), nullable=True)


class ColorPalette(Base):
    __tablename__ = "color_palettes"
    __table_args__ = (UniqueConstraint("name"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(200), index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    industry: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    brand_personality: Mapped[str | None] = mapped_column(String(240), nullable=True)
    intended_context: Mapped[str | None] = mapped_column(Text, nullable=True)
    review_status: Mapped[str] = mapped_column(String(32), default="pending_research", index=True)
    swatches: Mapped[list["ColorSwatch"]] = relationship(back_populates="palette", cascade="all, delete-orphan")


class ColorSwatch(Base):
    __tablename__ = "color_swatches"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    palette_id: Mapped[str] = mapped_column(ForeignKey("color_palettes.id", ondelete="CASCADE"), index=True)
    name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    hex_value: Mapped[str] = mapped_column(String(7))
    rgb_r: Mapped[int] = mapped_column()
    rgb_g: Mapped[int] = mapped_column()
    rgb_b: Mapped[int] = mapped_column()
    hsl_h: Mapped[float | None] = mapped_column(Float, nullable=True)
    hsl_s: Mapped[float | None] = mapped_column(Float, nullable=True)
    hsl_l: Mapped[float | None] = mapped_column(Float, nullable=True)
    color_role: Mapped[str] = mapped_column(String(80))
    intended_use: Mapped[str | None] = mapped_column(Text, nullable=True)
    palette: Mapped[ColorPalette] = relationship(back_populates="swatches")


class DesignExample(Base):
    __tablename__ = "design_examples"
    __table_args__ = (UniqueConstraint("url"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(240))
    url: Mapped[str] = mapped_column(String(2048), index=True)
    source_id: Mapped[str | None] = mapped_column(ForeignKey("sources.id", ondelete="SET NULL"), nullable=True)
    industry: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    review_status: Mapped[str] = mapped_column(String(32), default="pending_review", index=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    observations: Mapped[list["DesignObservation"]] = relationship(back_populates="example", cascade="all, delete-orphan")


class DesignObservation(Base):
    __tablename__ = "design_observations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    example_id: Mapped[str] = mapped_column(ForeignKey("design_examples.id", ondelete="CASCADE"), index=True)
    observation_type: Mapped[str] = mapped_column(String(80))
    observation: Mapped[str] = mapped_column(Text)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    verified: Mapped[bool] = mapped_column(default=False)
    example: Mapped[DesignExample] = relationship(back_populates="observations")
