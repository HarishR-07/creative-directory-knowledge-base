"""Authenticated M20 recommendation endpoints."""
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import AdminUser
from app.db import get_db
from app.m20.contracts import M20Request
from app.m20.recommendation_contracts import M20Recommendation
from app.m20.motion import recommend_motion
from app.m20.interaction import recommend_interaction
from app.m20.spatial import recommend_spatial
from app.m20.composition import recommend_composition
from app.m20.integrated_contracts import IntegratedExperienceRequest, IntegratedExperienceResult
from app.m20.integration import recommend_integrated

router = APIRouter(prefix="/api/v1", tags=["M20 creative intelligence"])
Db = Annotated[Session, Depends(get_db)]


@router.post("/motion/recommend", response_model=M20Recommendation)
def motion(request: M20Request, db: Db, _: AdminUser):
    return recommend_motion(db, request)


@router.post("/interaction/recommend", response_model=M20Recommendation)
def interaction(request: M20Request, db: Db, _: AdminUser):
    return recommend_interaction(db, request)


@router.post("/spatial-storytelling/recommend", response_model=M20Recommendation)
def spatial_storytelling(request: M20Request, db: Db, _: AdminUser):
    return recommend_spatial(db, request)


@router.post("/experience/composition", response_model=M20Recommendation)
def composition(request: M20Request, db: Db, _: AdminUser):
    return recommend_composition(db, request)


@router.post("/creative/experience", response_model=IntegratedExperienceResult)
def integrated_experience(request: IntegratedExperienceRequest, db: Db, _: AdminUser):
    return recommend_integrated(db, request)




