"""Read-only dashboard views over the existing knowledge tables."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.auth import AdminUser
from app.db import get_db
from app.models import (
    AuditLog,
    ColorPalette,
    DesignExample,
    DesignIntelligenceRecord,
    IndustryProfile,
    IngestionJob,
    KnowledgeEmbedding,
    KnowledgeItem,
    Source,
    Technology,
)
from app.schemas import ReviewDecision

router = APIRouter(prefix="/api/v1/dashboard", tags=["dashboard"])
DbSession = Annotated[Session, Depends(get_db)]


def _count(db: Session, model: type) -> int:
    return int(db.scalar(select(func.count()).select_from(model)) or 0)


@router.get("/overview")
def dashboard_overview(db: DbSession, _: AdminUser) -> dict:
    review_counts = dict(
        db.execute(
            select(KnowledgeItem.review_status, func.count())
            .group_by(KnowledgeItem.review_status)
        ).all()
    )
    job_counts = dict(db.execute(select(IngestionJob.status, func.count()).group_by(IngestionJob.status)).all())
    category_counts = [
        {"category": category, "count": count}
        for category, count in db.execute(
            select(KnowledgeItem.category, func.count())
            .group_by(KnowledgeItem.category)
            .order_by(func.count().desc(), KnowledgeItem.category)
        ).all()
    ]
    return {
        "knowledge_total": _count(db, KnowledgeItem),
        "knowledge_by_status": review_counts,
        "source_total": _count(db, Source),
        "technology_total": _count(db, Technology),
        "industry_total": _count(db, IndustryProfile),
        "design_example_total": _count(db, DesignExample),
        "embedding_total": _count(db, KnowledgeEmbedding),
        "ingestion_jobs_by_status": job_counts,
        "categories": category_counts,
    }


@router.get("/catalogue")
def dashboard_catalogue(
    db: DbSession,
    _: AdminUser,
    collection: str = Query(min_length=1, max_length=40),
    category: Annotated[str | None, Query(max_length=100)] = None,
    technology: Annotated[str | None, Query(max_length=100)] = None,
    review_status: Annotated[str | None, Query(max_length=32)] = None,
) -> list[dict]:
    if collection == "technologies":
        rows = db.scalars(select(Technology).order_by(Technology.category, Technology.name))
        return [
            {
                "id": row.id,
                "name": row.name,
                "category": row.category,
                "documentation_url": row.official_documentation_url,
                "review_status": row.review_status,
                "research": row.research_data or {},
            }
            for row in rows
        ]
    if collection == "industries":
        rows = db.scalars(select(IndustryProfile).order_by(IndustryProfile.name))
        return [
            {"id": row.id, "name": row.name, "slug": row.slug, "review_status": row.review_status, "profile": row.profile_data}
            for row in rows
        ]
    if collection == "colors":
        palettes = db.scalars(
            select(ColorPalette).options(selectinload(ColorPalette.swatches)).order_by(ColorPalette.name)
        )
        palette_rows = [
            {
                "kind": "palette",
                "id": row.id,
                "name": row.name,
                "description": row.description,
                "industry": row.industry,
                "brand_personality": row.brand_personality,
                "intended_context": row.intended_context,
                "review_status": row.review_status,
                "swatches": [
                    {"name": swatch.name, "hex": swatch.hex_value, "role": swatch.color_role, "use": swatch.intended_use}
                    for swatch in row.swatches
                ],
            }
            for row in palettes
        ]
        topics = db.scalars(
            select(DesignIntelligenceRecord)
            .where(DesignIntelligenceRecord.domain.in_(["colour_relationship", "colour_accessibility", "colour_system"]))
            .order_by(DesignIntelligenceRecord.title)
        )
        topic_rows = [
            {
                **row.record_data,
                "kind": "principle",
                "id": row.id,
                "name": row.title,
                "domain": row.domain,
                "review_status": row.review_status,
            }
            for row in topics
        ]
        return topic_rows + palette_rows
    if collection == "examples":
        rows = db.scalars(
            select(DesignExample).options(selectinload(DesignExample.observations)).order_by(DesignExample.name)
        )
        return [
            {
                "id": row.id,
                "name": row.name,
                "url": row.url,
                "industry": row.industry,
                "review_status": row.review_status,
                "reviewed_at": row.reviewed_at.isoformat() if row.reviewed_at else None,
                "observations": [
                    {"type": observation.observation_type, "text": observation.observation, "verified": observation.verified}
                    for observation in row.observations
                ],
            }
            for row in rows
        ]
    domain_by_collection = {
        "typography": "typography",
        "layouts": "layout_pattern",
        "ux": "ux_principle",
        "accessibility": "accessibility",
        "brand": "brand_pattern",
        "motion": "motion_pattern",
        "three_d": "three_d_pattern",
        "colour_topics": "colour_relationship",
        "colour_accessibility": "colour_accessibility",
        "colour_system": "colour_system",
    }
    domain = domain_by_collection.get(collection)
    if domain is None:
        raise HTTPException(status_code=404, detail="Unknown dashboard collection")
    statement = select(DesignIntelligenceRecord).where(DesignIntelligenceRecord.domain == domain)
    if review_status:
        statement = statement.where(DesignIntelligenceRecord.review_status == review_status)
    rows = list(db.scalars(statement.order_by(DesignIntelligenceRecord.title)))
    if category:
        rows = [row for row in rows if row.record_data.get("pattern_category") == category]
    if technology:
        rows = [
            row for row in rows
            if technology.casefold() in {str(value).casefold() for value in row.record_data.get("recommended_technologies", [])}
        ]
    return [
        {
            **row.record_data,
            "id": row.id,
            "name": row.title,
            "domain": row.domain,
            "review_status": row.review_status,
        }
        for row in rows
    ]


@router.post("/motion/{record_id}/review")
def review_motion_record(record_id: str, decision: ReviewDecision, db: DbSession, actor: AdminUser) -> dict:
    record = db.get(DesignIntelligenceRecord, record_id)
    if record is None or record.domain != "motion_pattern":
        raise HTTPException(status_code=404, detail="Motion pattern not found")
    if decision.status not in {"approved", "rejected", "research_required", "archived"} or (decision.status != "approved" and len(decision.note.strip()) < 8):
        raise HTTPException(status_code=422, detail="A supported review status and meaningful reviewer note are required")
    previous_status = record.review_status
    record.review_status = decision.status
    db.add(AuditLog(
        actor=actor,
        action="motion_pattern.reviewed",
        entity_type="design_intelligence_record",
        entity_id=record.id,
        details={"previous_status": previous_status, "new_status": decision.status, "note": decision.note},
    ))
    db.commit()
    return {"id": record.id, "review_status": record.review_status}


@router.get("/jobs")
def dashboard_jobs(
    db: DbSession,
    _: AdminUser,
    limit: int = Query(default=100, ge=1, le=200),
) -> list[dict]:
    rows = db.scalars(select(IngestionJob).order_by(IngestionJob.created_at.desc()).limit(limit))
    return [
        {
            "id": row.id,
            "source_id": row.source_id,
            "job_type": row.job_type,
            "status": row.status,
            "result": row.result_data,
            "created_by": row.created_by,
            "created_at": row.created_at.isoformat(),
        }
        for row in rows
    ]


@router.get("/recent-audit")
def dashboard_recent_audit(
    db: DbSession,
    _: AdminUser,
    limit: int = Query(default=20, ge=1, le=100),
) -> list[dict]:
    rows = db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit))
    return [
        {
            "id": row.id,
            "actor": row.actor,
            "action": row.action,
            "entity_type": row.entity_type,
            "entity_id": row.entity_id,
            "details": row.details,
            "created_at": row.created_at.isoformat(),
        }
        for row in rows
    ]
