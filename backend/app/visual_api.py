"""Authenticated visual proposal and recommendation boundaries."""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import AdminUser
from app.db import get_db
from app.visual_intelligence.catalogue import create_proposal
from app.visual_intelligence.contracts import (
    Contract, DOMAIN_MEANINGS, Domain, DomainDecision, RecordId, VisualRequest,
)
from app.visual_intelligence.service import recommend
from app.visual_intelligence.colour import ColourResult, colour_system
from app.visual_intelligence.layout import LayoutResult, layout_system
from app.visual_intelligence.imagery import ImageryResult, art_direction
from app.visual_intelligence.components import ComponentRequest, ComponentResult, component_selection
from app.visual_intelligence.direction import DirectionRequest, DirectionResult, recommend_direction
from app.m20 import contracts as m20_contracts  # Register the strict M20 knowledge schemas.

router = APIRouter(prefix="/api/v1/visual", tags=["visual intelligence"])
Db = Annotated[Session, Depends(get_db)]


class Proposal(Contract):
    source_id: RecordId
    payload: dict = Field(description="Versioned domain payload, validated by its registered schema")


@router.get("/domains")
def domains(_: AdminUser):
    return {d.value: text for d, text in DOMAIN_MEANINGS.items()}


@router.post("/proposals", status_code=201)
def propose(request: Proposal, db: Db, actor: AdminUser):
    try:
        row = create_proposal(db, request.payload, request.source_id, actor)
    except IntegrityError:
        raise HTTPException(409, "A matching proposal already exists") from None
    except (ValueError, TypeError, KeyError):
        raise HTTPException(422, "Invalid visual proposal or source reference") from None
    return {"id": row.id, "domain": row.domain, "review_status": row.review_status}


@router.post("/domains/{domain}/recommend", response_model=DomainDecision)
def recommend_domain(domain: Domain, request: VisualRequest, db: Db, _: AdminUser):
    return recommend(db, domain, request)


@router.post("/colour/system", response_model=ColourResult)
def recommend_colour(request: VisualRequest, db: Db, _: AdminUser):
    return colour_system(db, request)


@router.post("/layout/system", response_model=LayoutResult)
def recommend_layout(request: VisualRequest, db: Db, _: AdminUser):
    return layout_system(db, request)


@router.post("/imagery/art-direction", response_model=ImageryResult)
def recommend_art_direction(request: VisualRequest, db: Db, _: AdminUser):
    return art_direction(db, request)


@router.post("/components/select", response_model=ComponentResult)
def recommend_components(request: ComponentRequest, db: Db, _: AdminUser):
    return component_selection(db, request)


@router.post("/directions", response_model=DirectionResult)
def visual_directions(request: DirectionRequest, db: Db, _: AdminUser):
    return recommend_direction(db, request)
