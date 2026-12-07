from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Source(Base):
    __tablename__ = "sources"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(240), unique=True, index=True)
    url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    source_type: Mapped[str] = mapped_column(String(64), default="other")
    usage_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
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
    review_status: Mapped[str] = mapped_column(String(32), default="pending_review", index=True)
    source_id: Mapped[str | None] = mapped_column(ForeignKey("sources.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
    source: Mapped[Source | None] = relationship(back_populates="knowledge_items")
    reviews: Mapped[list["ReviewHistory"]] = relationship(back_populates="knowledge_item", cascade="all, delete-orphan")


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

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    category: Mapped[str] = mapped_column(String(100), index=True)
    official_documentation_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    review_status: Mapped[str] = mapped_column(String(32), default="pending_research", index=True)
    source_id: Mapped[str | None] = mapped_column(ForeignKey("sources.id", ondelete="SET NULL"), nullable=True)


class IndustryProfile(Base):
    __tablename__ = "industry_profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    slug: Mapped[str] = mapped_column(String(180), unique=True, index=True)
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

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(200), unique=True, index=True)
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
    hsl_h: Mapped[float | None] = mapped_column(nullable=True)
    hsl_s: Mapped[float | None] = mapped_column(nullable=True)
    hsl_l: Mapped[float | None] = mapped_column(nullable=True)
    color_role: Mapped[str] = mapped_column(String(80))
    intended_use: Mapped[str | None] = mapped_column(Text, nullable=True)
    palette: Mapped[ColorPalette] = relationship(back_populates="swatches")


class DesignExample(Base):
    __tablename__ = "design_examples"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(240))
    url: Mapped[str] = mapped_column(String(2048), unique=True)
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
    confidence: Mapped[float | None] = mapped_column(nullable=True)
    verified: Mapped[bool] = mapped_column(default=False)
    example: Mapped[DesignExample] = relationship(back_populates="observations")
