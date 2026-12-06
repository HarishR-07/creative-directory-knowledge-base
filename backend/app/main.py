from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db import Base, engine, get_db
from app.auth import AdminUser, authenticate, issue_access_token
from app.models import KnowledgeItem, ReviewHistory, Source
from app.schemas import KnowledgeCreate, KnowledgeRead, KnowledgeUpdate, LoginRequest, ReviewDecision, SourceCreate, SourceRead, TokenResponse


@asynccontextmanager
async def lifespan(_: FastAPI):
    yield


app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)
DbSession = Annotated[Session, Depends(get_db)]


@app.get("/health")
def health():
    return {"status": "ok", "environment": settings.app_env}


@app.post("/api/v1/auth/token", response_model=TokenResponse)
def login(payload: LoginRequest):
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
def create_source(payload: SourceCreate, db: DbSession, _: AdminUser):
    if db.scalar(select(Source).where(Source.name == payload.name.strip())):
        raise HTTPException(status_code=409, detail="A source with this name already exists")
    source = Source(**payload.model_dump(mode="json"), name=payload.name.strip())
    db.add(source)
    db.commit()
    db.refresh(source)
    return source


@app.get("/api/v1/sources", response_model=list[SourceRead])
def list_sources(db: DbSession, _: AdminUser):
    return list(db.scalars(select(Source).order_by(Source.name)))


@app.post("/api/v1/knowledge", response_model=KnowledgeRead, status_code=201)
def create_knowledge(payload: KnowledgeCreate, db: DbSession, _: AdminUser):
    if payload.source_id and db.get(Source, payload.source_id) is None:
        raise HTTPException(status_code=404, detail="Source not found")
    normalized = " ".join(payload.title.casefold().split())
    if db.scalar(select(KnowledgeItem).where(KnowledgeItem.normalized_title == normalized)):
        raise HTTPException(status_code=409, detail="A knowledge item with this title already exists")
    item = KnowledgeItem(**payload.model_dump(), title=payload.title.strip(), normalized_title=normalized)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@app.get("/api/v1/knowledge", response_model=list[KnowledgeRead])
def list_knowledge(
    db: DbSession,
    _: AdminUser,
    category: str | None = None,
    status: str | None = Query(default=None, alias="review_status"),
    q: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
):
    statement = select(KnowledgeItem)
    if category:
        statement = statement.where(KnowledgeItem.category == category)
    if status:
        statement = statement.where(KnowledgeItem.review_status == status)
    if q:
        statement = statement.where(KnowledgeItem.title.ilike(f"%{q}%") | KnowledgeItem.summary.ilike(f"%{q}%"))
    return list(db.scalars(statement.order_by(KnowledgeItem.updated_at.desc()).limit(limit)))


@app.get("/api/v1/knowledge/{item_id}", response_model=KnowledgeRead)
def get_knowledge(item_id: str, db: DbSession, _: AdminUser):
    item = db.get(KnowledgeItem, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Knowledge item not found")
    return item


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
    db.commit()
    db.refresh(item)
    return item


@app.post("/api/v1/knowledge/{item_id}/review", response_model=KnowledgeRead)
def review_knowledge(item_id: str, decision: ReviewDecision, db: DbSession, actor: AdminUser):
    item = db.get(KnowledgeItem, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Knowledge item not found")
    review = ReviewHistory(
        knowledge_item_id=item.id,
        previous_status=item.review_status,
        new_status=decision.status,
        actor=actor,
        note=decision.note,
    )
    item.review_status = decision.status
    db.add(review)
    db.commit()
    db.refresh(item)
    return item
