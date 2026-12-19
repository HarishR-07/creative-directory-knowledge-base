"""Stable service exports for M20 domain recommendation functions."""
from app.m20.composition import recommend_composition
from app.m20.integration import recommend_integrated
from app.m20.interaction import recommend_interaction
from app.m20.motion import recommend_motion
from app.m20.spatial import recommend_spatial

__all__ = ["recommend_motion", "recommend_interaction", "recommend_spatial",
           "recommend_composition", "recommend_integrated"]
