from contextlib import asynccontextmanager
import csv
from io import StringIO
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.creative_engine.schemas import CreativeBriefRequest, WebsiteBlueprintRequest
from app.creative_engine.providers import ProviderUnavailable
from app.creative_engine.reasoning import generate_creative_directions
from app.creative_engine.service import build_blueprint_preview, understand_brand
from app.creative_engine.blueprint import (
    BlueprintInputMismatch,
    DirectionSelectionRequired,
    build_website_blueprint,
)
from app.dashboard import router as dashboard_router
from app.db import get_db
from app.auth import AdminUser, authenticate, authentication_configured, issue_access_token
from app.intelligence.colors import contrast_ratio
from app.ingestion.manual import ingest_manual_text
from app.models import AuditLog, IngestionJob, KnowledgeFacet, KnowledgeItem, ReviewHistory, Source
from app.retrieval.providers import EmbeddingProviderUnavailable, get_embedding_provider
from app.retrieval.service import generate_item_embeddings, search_knowledge
from app.security.middleware import RequestBodyLimitMiddleware
from app.schemas import ContrastRequest, ContrastResponse, EmbeddingGenerationResult, ImportIssue, ImportResult, IngestionJobRead, KnowledgeCreate, KnowledgeFacetUpdate, KnowledgeImportRequest, KnowledgeRead, KnowledgeSearchResponse, KnowledgeUpdate, LoginRequest, ManualIngestionCreate, ReviewDecision, SourceCreate, SourceRead, TokenResponse, VALID_EVIDENCE_CLASSIFICATIONS


@asynccontextmanager
async def lifespan(_: FastAPI):
    yield


production_mode = settings.app_env.casefold() == "production"
app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    lifespan=lifespan,
    docs_url=None if production_mode else "/docs",
    redoc_url=None if production_mode else "/redoc",
    openapi_url=None if production_mode else "/openapi.json",
)
app.add_middleware(RequestBodyLimitMiddleware, max_bytes=2_000_000)
app.include_router(dashboard_router)
DbSession = Annotated[Session, Depends(get_db)]


def spreadsheet_safe_cell(value):
    if not isinstance(value, str):
        return value
    trimmed = value.lstrip("\ufeff \t\r\n")
    if value.startswith(("\t", "\r", "\n")) or trimmed[:1] in {"=", "+", "-", "@"}:
        return "'" + value
    return value


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/v1/creative/brand-profile")
def create_brand_profile(payload: CreativeBriefRequest, db: DbSession):
    """Return a deterministic, provenance-labelled profile without persistence."""
    profile = understand_brand(payload, db)
    return profile.model_dump()


@app.post("/api/v1/creative/directions")
def create_creative_directions(payload: CreativeBriefRequest, db: DbSession):
    profile = understand_brand(payload, db)
    return generate_creative_directions(profile, db).model_dump()


@app.post("/api/v1/creative/blueprint-preview")
def create_blueprint_preview(payload: CreativeBriefRequest, db: DbSession):
    try:
        return build_blueprint_preview(payload, db)
    except ProviderUnavailable:
        raise HTTPException(status_code=503, detail={"code": "creative_provider_unavailable"}) from None


@app.post("/api/v1/creative/blueprint", response_model=None)
def create_website_blueprint(payload: WebsiteBlueprintRequest, db: DbSession):
    """Return a complete deterministic website blueprint without persistence."""
    try:
        return build_website_blueprint(payload, db).model_dump(mode="json")
    except DirectionSelectionRequired as exc:
        raise HTTPException(status_code=409, detail={"code": "direction_selection_required", "message": str(exc)}) from None
    except BlueprintInputMismatch as exc:
        raise HTTPException(status_code=422, detail={"code": "blueprint_input_mismatch", "message": str(exc)}) from None
    except ProviderUnavailable:
        raise HTTPException(status_code=503, detail={"code": "creative_provider_unavailable"}) from None


@app.post("/api/v1/colors/contrast", response_model=ContrastResponse)
def calculate_color_contrast(payload: ContrastRequest):
    try:
        ratio = contrast_ratio(payload.foreground, payload.background)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    return ContrastResponse(
        foreground=payload.foreground.upper(),
        background=payload.background.upper(),
        ratio=round(ratio, 4),
    )


@app.post("/api/v1/auth/token", response_model=TokenResponse)
def login(payload: LoginRequest):
    if not authentication_configured():
        raise HTTPException(status_code=503, detail="Authentication is not configured securely")
    if not authenticate(payload.username, payload.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return {
        "access_token": issue_access_token(payload.username),
        "token_type": "bearer",
        "expires_in": settings.access_token_minutes * 60,
    }


@app.post("/api/v1/sources", response_model=SourceRead, status_code=201)
def create_source(payload: SourceCreate, db: DbSession, actor: AdminUser):
    if db.scalar(select(Source).where(Source.name == payload.name.strip())):
        raise HTTPException(status_code=409, detail="A source with this name already exists")
    source_data = payload.model_dump(mode="json")
    source_data["name"] = payload.name.strip()
    source = Source(**source_data)
    db.add(source)
    db.flush()
    db.add(
        AuditLog(
            actor=actor,
            action="source.created",
            entity_type="source",
            entity_id=source.id,
            details={"source_type": source.source_type},
        )
    )
    db.commit()
    db.refresh(source)
    return source


@app.get("/api/v1/sources", response_model=list[SourceRead])
def list_sources(db: DbSession, _: AdminUser):
    return list(db.scalars(select(Source).order_by(Source.name)))


@app.post("/api/v1/knowledge", response_model=KnowledgeRead, status_code=201)
def create_knowledge(payload: KnowledgeCreate, db: DbSession, actor: AdminUser):
    if payload.source_id and db.get(Source, payload.source_id) is None:
        raise HTTPException(status_code=404, detail="Source not found")
    normalized = " ".join(payload.title.casefold().split())
    if db.scalar(select(KnowledgeItem).where(KnowledgeItem.normalized_title == normalized)):
        raise HTTPException(status_code=409, detail="A knowledge item with this title already exists")
    item_data = payload.model_dump()
    item_data.update(title=payload.title.strip(), normalized_title=normalized)
    item = KnowledgeItem(**item_data)
    db.add(item)
    db.flush()
    db.add(
        AuditLog(
            actor=actor,
            action="knowledge.created",
            entity_type="knowledge_item",
            entity_id=item.id,
            details={"category": item.category, "review_status": item.review_status},
        )
    )
    db.commit()
    db.refresh(item)
    return item


@app.get("/api/v1/knowledge")
def list_knowledge(
    db: DbSession,
    _: AdminUser,
    category: str | None = None,
    status: str | None = None,
    q: str | None = None,
    industry: str | None = None,
    source_id: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
):
    statement = select(KnowledgeItem).outerjoin(KnowledgeItem.source).outerjoin(KnowledgeItem.facets)
    if category:
        statement = statement.where(KnowledgeItem.category == category)
    if status:
        statement = statement.where(KnowledgeItem.review_status == status)
    if q:
        pattern = f"%{q}%"
        statement = statement.where(KnowledgeItem.title.ilike(pattern) | KnowledgeItem.summary.ilike(pattern) | KnowledgeItem.details.ilike(pattern))
    if industry:
        statement = statement.where(KnowledgeFacet.facet_type == "industry", KnowledgeFacet.normalized_value == " ".join(industry.casefold().split()))
    if source_id:
        statement = statement.where(KnowledgeItem.source_id == source_id)
    count_statement = select(func.count(func.distinct(KnowledgeItem.id))).select_from(KnowledgeItem).outerjoin(KnowledgeItem.facets)
    if category:
        count_statement = count_statement.where(KnowledgeItem.category == category)
    if status:
        count_statement = count_statement.where(KnowledgeItem.review_status == status)
    if q:
        count_statement = count_statement.where(KnowledgeItem.title.ilike(pattern) | KnowledgeItem.summary.ilike(pattern) | KnowledgeItem.details.ilike(pattern))
    if industry:
        count_statement = count_statement.where(KnowledgeFacet.facet_type == "industry", KnowledgeFacet.normalized_value == " ".join(industry.casefold().split()))
    if source_id:
        count_statement = count_statement.where(KnowledgeItem.source_id == source_id)
    total = db.scalar(count_statement) or 0
    items = list(db.scalars(statement.distinct().order_by(KnowledgeItem.updated_at.desc()).offset((page - 1) * page_size).limit(page_size)).unique())
    serialized = [KnowledgeRead.model_validate(item) for item in items]
    return {"items": serialized, "total": total, "page": page, "page_size": page_size, "pages": (total + page_size - 1) // page_size}


@app.get("/api/v1/knowledge/{item_id}")
def get_knowledge(item_id: str, db: DbSession, _: AdminUser):
    item = db.get(KnowledgeItem, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Knowledge item not found")
    return {"item": KnowledgeRead.model_validate(item), "source": SourceRead.model_validate(item.source) if item.source else None, "facets": [{"type": facet.facet_type, "value": facet.value} for facet in item.facets], "reviews": [{"previous_status": review.previous_status, "new_status": review.new_status, "actor": review.actor, "note": review.note, "created_at": review.created_at.isoformat()} for review in sorted(item.reviews, key=lambda review: review.created_at, reverse=True)]}


@app.patch("/api/v1/knowledge/{item_id}", response_model=KnowledgeRead)
def update_knowledge(item_id: str, payload: KnowledgeUpdate, db: DbSession, _: AdminUser):
    item = db.get(KnowledgeItem, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Knowledge item not found")
    changes = payload.model_dump(exclude_unset=True)
    if "source_id" in changes and changes["source_id"] and db.get(Source, changes["source_id"]) is None:
        raise HTTPException(status_code=404, detail="Source not found")
    if "title" in changes:
        changes["title"] = changes["title"].strip()
        changes["normalized_title"] = " ".join(changes["title"].casefold().split())
        duplicate = db.scalar(
            select(KnowledgeItem).where(
                KnowledgeItem.normalized_title == changes["normalized_title"],
                KnowledgeItem.id != item_id,
            )
        )
        if duplicate:
            raise HTTPException(status_code=409, detail="A knowledge item with this title already exists")
    for key, value in changes.items():
        setattr(item, key, value)
    if changes:
        previous_status = item.review_status
        item.chunks.clear()
        if previous_status == "approved":
            item.review_status = "pending_review"
            db.add(
                ReviewHistory(
                    knowledge_item_id=item.id,
                    previous_status=previous_status,
                    new_status="pending_review",
                    actor=_,
                    note="Edited content requires review before retrieval or re-embedding.",
                )
            )
        db.add(
            AuditLog(
                actor=_,
                action="knowledge.updated",
                entity_type="knowledge_item",
                entity_id=item.id,
                details={"fields": sorted(changes)},
            )
        )
    db.commit()
    db.refresh(item)
    return item


@app.post("/api/v1/knowledge/{item_id}/review", response_model=KnowledgeRead)
def review_knowledge(item_id: str, decision: ReviewDecision, db: DbSession, actor: AdminUser):
    item = db.get(KnowledgeItem, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Knowledge item not found")
    allowed_transitions = {"draft": {"pending_review", "research_required", "rejected", "archived"}, "pending_review": {"approved", "rejected", "research_required", "archived"}, "research_required": {"pending_review", "rejected", "archived"}, "approved": {"archived"}, "rejected": {"pending_review", "archived"}, "archived": {"pending_review"}}
    if decision.status not in allowed_transitions.get(item.review_status, set()):
        raise HTTPException(status_code=409, detail=f"Cannot transition knowledge from {item.review_status} to {decision.status}")
    if decision.status == "approved":
        confirmations = (decision.source_inspected, decision.claim_supported,
                         decision.classification_appropriate, decision.limitations_accurate)
        if not all(confirmations):
            raise HTTPException(status_code=422, detail="Approval requires source inspection, claim support, classification, and limitations confirmations")
        if item.evidence_classification not in VALID_EVIDENCE_CLASSIFICATIONS:
            raise HTTPException(status_code=422, detail="Assign a valid evidence classification before approval")
        if item.evidence_classification != "hypothesis":
            source = db.get(Source, item.source_id) if item.source_id else None
            if source is None or not source.url:
                raise HTTPException(status_code=422, detail="A traceable source URL is required before approval")
            if not (item.source_locator or "").strip():
                raise HTTPException(status_code=422, detail="A source locator is required before approval")
    if decision.status in {"approved", "rejected", "research_required", "archived"} and len(decision.note.strip()) < 8:
        raise HTTPException(status_code=422, detail="A meaningful rationale is required")
    review = ReviewHistory(
        knowledge_item_id=item.id,
        previous_status=item.review_status,
        new_status=decision.status,
        actor=actor,
        note=decision.note,
    )
    item.review_status = decision.status
    if decision.status != "approved":
        item.chunks.clear()
    db.add(review)
    db.add(
        AuditLog(
            actor=actor,
            action="knowledge.reviewed",
            entity_type="knowledge_item",
            entity_id=item.id,
            details={"previous_status": review.previous_status, "new_status": decision.status,
                     "note": decision.note, "confirmations": decision.model_dump(exclude={"status", "note"})},
        )
    )
    db.commit()
    db.refresh(item)
    return item


@app.put("/api/v1/knowledge/{item_id}/facets")
def update_knowledge_facets(item_id: str, payload: KnowledgeFacetUpdate, db: DbSession, actor: AdminUser):
    item = db.get(KnowledgeItem, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Knowledge item not found")
    item.facets.clear()
    facets = payload.model_dump()
    for facet_type, values in facets.items():
        seen: set[str] = set()
        for value in values:
            normalized = " ".join(value.casefold().split())
            if normalized in seen:
                continue
            seen.add(normalized)
            item.facets.append(
                KnowledgeFacet(facet_type=facet_type, value=value, normalized_value=normalized)
            )
    previous_status = item.review_status
    item.chunks.clear()
    if previous_status == "approved":
        item.review_status = "pending_review"
        db.add(
            ReviewHistory(
                knowledge_item_id=item.id,
                previous_status=previous_status,
                new_status="pending_review",
                actor=actor,
                note="Retrieval facets changed; review required before retrieval or re-embedding.",
            )
        )
    db.add(
        AuditLog(
            actor=actor,
            action="knowledge.facets_updated",
            entity_type="knowledge_item",
            entity_id=item.id,
            details={"facet_types": sorted(facets)},
        )
    )
    db.commit()
    return {"knowledge_item_id": item.id, "review_status": item.review_status, "facets": facets}


@app.get("/api/v1/search", response_model=KnowledgeSearchResponse)
def search_endpoint(
    db: DbSession,
    _: AdminUser,
    q: str = Query(min_length=1, max_length=1000),
    category: str | None = None,
    industry: str | None = None,
    technology: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
):
    try:
        provider = get_embedding_provider(settings.embedding_provider)
        results, mode = search_knowledge(
            db,
            q,
            category=category,
            industry=industry,
            technology=technology,
            provider=provider,
            limit=limit,
        )
    except EmbeddingProviderUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from None
    except ValueError as exc:
        raise HTTPException(status_code=502, detail=f"Embedding provider returned invalid data: {exc}") from None
    return {"retrieval_mode": mode, "results": results}


@app.post("/api/v1/knowledge/{item_id}/embeddings", response_model=EmbeddingGenerationResult)
def create_item_embeddings(item_id: str, db: DbSession, actor: AdminUser):
    try:
        provider = get_embedding_provider(settings.embedding_provider)
        if provider is None:
            raise HTTPException(status_code=503, detail="No embedding provider is configured")
        return generate_item_embeddings(db, item_id, provider, actor)
    except EmbeddingProviderUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from None
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from None
    except PermissionError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from None
    except ValueError as exc:
        raise HTTPException(status_code=502, detail=f"Embedding provider returned invalid data: {exc}") from None


@app.post("/api/v1/ingestion/manual-text", response_model=IngestionJobRead, status_code=201)
def create_manual_ingestion(
    payload: ManualIngestionCreate,
    db: DbSession,
    actor: AdminUser,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key", min_length=1, max_length=128)] = None,
):
    try:
        return ingest_manual_text(payload, db, actor, idempotency_key)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from None
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from None


@app.get("/api/v1/ingestion/jobs/{job_id}", response_model=IngestionJobRead)
def get_ingestion_job(job_id: str, db: DbSession, _: AdminUser):
    job = db.get(IngestionJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Ingestion job not found")
    return job


def _import_items(payloads: list[KnowledgeCreate], db: Session) -> ImportResult:
    existing = set(db.scalars(select(KnowledgeItem.normalized_title)))
    pending: set[str] = set()
    additions: list[KnowledgeItem] = []
    issues: list[ImportIssue] = []
    skipped = 0
    for row_number, payload in enumerate(payloads, start=1):
        normalized = " ".join(payload.title.casefold().split())
        if normalized in existing or normalized in pending:
            skipped += 1
            issues.append(ImportIssue(row=row_number, message="Duplicate title"))
            continue
        if payload.source_id and db.get(Source, payload.source_id) is None:
            skipped += 1
            issues.append(ImportIssue(row=row_number, message="Source not found"))
            continue
        item_data = payload.model_dump()
        item_data.update(title=payload.title.strip(), normalized_title=normalized)
        additions.append(KnowledgeItem(**item_data))
        pending.add(normalized)
    db.add_all(additions)
    db.flush()
    return ImportResult(imported=len(additions), skipped=skipped, issues=issues)


@app.post("/api/v1/import/json", response_model=ImportResult)
def import_json(payload: KnowledgeImportRequest, db: DbSession, actor: AdminUser):
    result = _import_items(payload.items, db)
    db.add(
        AuditLog(
            actor=actor,
            action="knowledge.imported.json",
            entity_type="import",
            entity_id="json_import",
            details={"imported": result.imported, "skipped": result.skipped},
        )
    )
    db.commit()
    return result


@app.post("/api/v1/import/csv", response_model=ImportResult)
async def import_csv(request: Request, db: DbSession, actor: AdminUser):
    raw = await request.body()
    if len(raw) > 2_000_000:
        raise HTTPException(status_code=413, detail="CSV import exceeds the 2 MB limit")
    try:
        content = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="CSV must use UTF-8 encoding") from None
    reader = csv.DictReader(StringIO(content))
    required = {"title", "category", "summary"}
    if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
        raise HTTPException(status_code=422, detail="CSV requires title, category, and summary columns")
    payloads: list[KnowledgeCreate] = []
    issues: list[ImportIssue] = []
    for row_number, row in enumerate(reader, start=2):
        if row_number > 502:
            raise HTTPException(status_code=413, detail="CSV import is limited to 500 rows")
        try:
            payloads.append(KnowledgeCreate.model_validate(row))
        except Exception as exc:
            issues.append(ImportIssue(row=row_number, message=f"Invalid row: {exc.__class__.__name__}"))
    result = _import_items(payloads, db) if payloads else ImportResult(imported=0, skipped=0, issues=[])
    result.skipped += len(issues)
    result.issues = issues + [issue.model_copy(update={"row": issue.row + 1}) for issue in result.issues]
    db.add(
        AuditLog(
            actor=actor,
            action="knowledge.imported.csv",
            entity_type="import",
            entity_id="csv_import",
            details={"imported": result.imported, "skipped": result.skipped},
        )
    )
    db.commit()
    return result


@app.get("/api/v1/export/approved.csv")
def export_approved_csv(db: DbSession, actor: AdminUser):
    items = list(db.scalars(
        select(KnowledgeItem).where(KnowledgeItem.review_status == "approved").order_by(KnowledgeItem.title)
    ))
    output = StringIO(newline="")
    fields = ["id", "title", "knowledge_type", "category", "summary", "details", "source_id", "created_at", "updated_at"]
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()
    for item in items:
        writer.writerow({field: spreadsheet_safe_cell(getattr(item, field)) for field in fields})
    db.add(
        AuditLog(
            actor=actor,
            action="knowledge.exported.approved_csv",
            entity_type="export",
            entity_id="approved_csv",
            details={"record_count": len(items)},
        )
    )
    db.commit()
    return Response(
        content=output.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=approved-knowledge.csv"},
    )
