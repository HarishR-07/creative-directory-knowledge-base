"""Unified administrative review views over existing history and audit tables."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, HttpUrl
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import AdminUser
from app.db import get_db
from app.models import AuditLog, DesignIntelligenceRecord, KnowledgeItem, ReviewHistory, Source
from app.review_service import ENTITY_NAMES, REVIEW_MODELS, ReviewError, apply_review
from app.schemas import EvidenceClassification, ReviewDecision

router = APIRouter(prefix="/api/v1/reviews", tags=["reviews"])
DbSession = Annotated[Session, Depends(get_db)]


class EvidenceUpdate(BaseModel):
    note: str = Field(min_length=8, max_length=4000)
    source_id: str | None = None
    evidence: dict | None = None
    source_locator: str | None = Field(default=None, max_length=500)
    evidence_classification: EvidenceClassification | None = None
    official_documentation_url: HttpUrl | None = None


def get_record(db, kind, record_id):
    model = REVIEW_MODELS.get(kind)
    record = db.get(model, record_id) if model else None
    if record is None:
        raise HTTPException(404, "Review record not found")
    return record


def record_summary(kind, record):
    return {"kind": kind, "id": record.id, "title": getattr(record, "title", None) or getattr(record, "name", ""),
            "review_status": record.review_status}


def history_for(db, kind, record_id):
    if kind == "knowledge":
        rows = db.scalars(select(ReviewHistory).where(ReviewHistory.knowledge_item_id == record_id)
                          .order_by(ReviewHistory.created_at, ReviewHistory.id))
        return [{"id": row.id, "kind": kind, "entity_id": record_id, "action": "knowledge_item.reviewed",
                 "previous_status": row.previous_status, "new_status": row.new_status,
                 "actor": row.actor, "note": row.note, "created_at": row.created_at.isoformat()} for row in rows]
    rows = db.scalars(select(AuditLog).where(AuditLog.entity_type == ENTITY_NAMES[kind],
                                             AuditLog.entity_id == record_id)
                      .order_by(AuditLog.created_at, AuditLog.id))
    return [{"id": row.id, "kind": kind, "entity_id": record_id, "action": ENTITY_NAMES[kind] + ".reviewed",
             "previous_status": (row.details or {}).get("previous_status"),
             "new_status": (row.details or {}).get("new_status"), "actor": row.actor,
             "note": (row.details or {}).get("note"), "created_at": row.created_at.isoformat()}
            for row in rows if row.action in {ENTITY_NAMES[kind] + ".reviewed", "motion_pattern.reviewed"}]


@router.get("")
def review_queue(db: DbSession, _: AdminUser, kind: str | None = None, status: str | None = None,
                 page: int = Query(1, ge=1), page_size: int = Query(30, ge=1, le=100)):
    if kind is not None and kind not in REVIEW_MODELS:
        raise HTTPException(422, "Unknown review kind")
    rows = []
    for name, model in REVIEW_MODELS.items():
        if kind and name != kind:
            continue
        query = select(model)
        if status:
            query = query.where(model.review_status == status)
        else:
            query = query.where(model.review_status.in_(["pending_review", "pending_research", "research_required"]))
        rows.extend(record_summary(name, record) for record in db.scalars(query))
    rows.sort(key=lambda row: (row["title"].casefold(), row["kind"], row["id"]))
    start = (page - 1) * page_size
    return {"items": rows[start:start + page_size], "total": len(rows), "page": page, "page_size": page_size}


@router.get("/{kind}/{record_id}")
def review_detail(kind: str, record_id: str, db: DbSession, _: AdminUser):
    record = get_record(db, kind, record_id)
    source = db.get(Source, record.source_id) if getattr(record, "source_id", None) else None
    def as_object(value):
        return value if isinstance(value, dict) else {}
    if kind == "knowledge":
        evidence = {"summary": record.summary, "details": record.details,
                    "evidence_classification": record.evidence_classification, "source_locator": record.source_locator,
                    "category": record.category}
    elif kind == "design":
        evidence = {**as_object(record.record_data), "domain": record.domain}
    elif kind == "technology":
        evidence = {**as_object(record.research_data), "official_documentation_url": record.official_documentation_url}
    else:
        evidence = dict(as_object(record.profile_data))
        patterns = evidence.get("decision_patterns")
        ids = {item_id for pattern in (patterns if isinstance(patterns, list) else []) if isinstance(pattern, dict)
               for item_id in (pattern.get("evidence_item_ids") if isinstance(pattern.get("evidence_item_ids"), list) else [])
               if isinstance(item_id, str)}
        evidence["referenced_knowledge"] = [
            {"id": item.id, "title": item.title, "review_status": item.review_status,
             "source_locator": item.source_locator} for item in db.scalars(select(KnowledgeItem).where(KnowledgeItem.id.in_(ids)))
        ]
    return {**record_summary(kind, record), "evidence": evidence,
            "source": {"id": source.id, "name": source.name, "url": source.url} if source else None}


@router.get("/{kind}/{record_id}/history")
def review_history(kind: str, record_id: str, db: DbSession, _: AdminUser):
    get_record(db, kind, record_id)
    return {"items": history_for(db, kind, record_id)}


@router.patch("/{kind}/{record_id}/evidence")
def update_evidence(kind: str, record_id: str, payload: EvidenceUpdate, db: DbSession, actor: AdminUser):
    record = get_record(db, kind, record_id)
    if record.review_status == "approved":
        raise HTTPException(409, "Archive approval before editing evidence")
    if len(payload.note.strip()) < 8:
        raise HTTPException(422, "A meaningful edit rationale is required")
    fields = payload.model_fields_set - {"note"}
    allowed = {
        "knowledge": {"source_id", "source_locator", "evidence_classification"},
        "design": {"source_id", "evidence"},
        "technology": {"source_id", "evidence", "official_documentation_url"},
        "industry": {"evidence"},
    }[kind]
    if not fields or not fields <= allowed:
        raise HTTPException(422, "Unsupported evidence fields for this entity")
    if "source_id" in fields and payload.source_id and db.get(Source, payload.source_id) is None:
        raise HTTPException(422, "Linked source not found")
    if "evidence" in fields and payload.evidence is None:
        raise HTTPException(422, "Evidence must be an object")
    if isinstance(record, DesignIntelligenceRecord):
        from app.visual_intelligence.contracts import Domain
        if record.domain in {d.value for d in Domain}:
            raise HTTPException(409, "Create a new visual proposal to revise typed evidence")
        from app.typography_catalogue import DOMAIN_KINDS, TypographyError, validate_typography_record
        if record.domain in DOMAIN_KINDS:
            try:
                validate_typography_record(db, domain=record.domain, title=record.title, record_id=record.id,
                    data=payload.evidence if "evidence" in fields else record.record_data,
                    source_id=payload.source_id if "source_id" in fields else record.source_id)
            except TypographyError as error:
                raise HTTPException(422, str(error)) from error
    try:
        if "source_id" in fields:
            record.source_id = payload.source_id
        if kind == "knowledge":
            for field in ("source_locator", "evidence_classification"):
                if field in fields:
                    setattr(record, field, getattr(payload, field))
        elif "evidence" in fields:
            setattr(record, {"design": "record_data", "technology": "research_data", "industry": "profile_data"}[kind],
                    payload.evidence)
        if "official_documentation_url" in fields:
            record.official_documentation_url = str(payload.official_documentation_url) if payload.official_documentation_url else None
        db.add(AuditLog(actor=actor, action=ENTITY_NAMES[kind] + ".evidence_updated",
                        entity_type=ENTITY_NAMES[kind], entity_id=record_id,
                        details={"fields": sorted(fields), "note": payload.note}))
        db.commit()
    except Exception:
        db.rollback()
        raise
    return record_summary(kind, record)


@router.post("/{kind}/{record_id}/decision")
def review_decision(kind: str, record_id: str, decision: ReviewDecision, db: DbSession, actor: AdminUser):
    record = get_record(db, kind, record_id)
    try:
        apply_review(db, kind, record, decision, actor)
    except ReviewError as error:
        raise HTTPException(error.status_code, str(error)) from error
    return record_summary(kind, record)
