"""Administrative search and transfer for validated typography records."""
import json
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import AdminUser
from app.db import get_db
from app.models import DesignIntelligenceRecord
from app.typography_catalogue import TypographyError, _payload
from app.typography_schemas import FontFamilyPayload, TYPOGRAPHY_DOMAINS
from app.typography_transfer import CatalogueTransfer, export_catalogue, import_catalogue

router = APIRouter(prefix="/api/v1/typography", tags=["typography"])
DbSession = Annotated[Session, Depends(get_db)]
Kind = Literal["font_family", "classification", "pairing", "role", "system"]
PermissionFilter = Literal["website", "commercial_website", "self_hosting", "redistribution", "modification"]


def summary(row, payload):
    return {"id": row.id, "title": row.title, "kind": payload.kind,
            "review_status": row.review_status, "summary": payload.summary,
            **({"code": payload.code} if payload.kind == "classification" else {})}


@router.get("")
def list_typography(db: DbSession, _: AdminUser, q: str = "", kind: Kind | None = None,
                    classification: str | None = None, script: str | None = None,
                    asset_script: str | None = None, variable: bool | None = None,
                    permission: PermissionFilter | None = None,
                    permission_state: Literal["verified_permitted", "verified_restricted", "unknown"] = "verified_permitted",
                    role: str | None = None, usage: str | None = None, characteristic: str | None = None,
                    status: str | None = None, page: int = Query(1, ge=1),
                    page_size: int = Query(30, ge=1, le=100)):
    domains = [TYPOGRAPHY_DOMAINS[kind]] if kind else list(TYPOGRAPHY_DOMAINS.values())
    rows = db.scalars(select(DesignIntelligenceRecord).where(DesignIntelligenceRecord.domain.in_(domains))
                      .order_by(DesignIntelligenceRecord.title, DesignIntelligenceRecord.id)).all()
    results = []
    for row in rows:
        payload = _payload(row)
        if status and row.review_status != status:
            continue
        if q and q.casefold() not in (row.title + " " + payload.summary + " " + json.dumps(payload.model_dump(mode="json"), ensure_ascii=False)).casefold():
            continue
        if isinstance(payload, FontFamilyPayload):
            if classification and classification not in payload.classifications:
                continue
            if script and not any(c.script == script and c.coverage != "unknown" for c in payload.family_coverage):
                continue
            if usage and usage not in payload.intended_usage:
                continue
            if characteristic and not any(c.dimension == characteristic for c in payload.characteristics):
                continue
            if variable is not None or asset_script or permission:
                def matches(asset):
                    return ((variable is None or (asset.kind == "variable") == variable)
                        and (not asset_script or any(c.script == asset_script and c.coverage != "unknown" for c in asset.coverage))
                        and (not permission or getattr(asset.licensing, permission).state == permission_state))
                if not any(matches(asset) for asset in payload.assets):
                    continue
        elif any(x is not None and x != "" for x in (classification, script, asset_script, variable, permission, usage, characteristic)):
            continue
        if role:
            roles = ([payload.style.role] if payload.kind == "role" else
                     [s.role for s in payload.roles] if payload.kind == "system" else
                     [r for m in [payload.primary, payload.secondary, *payload.additional] for r in m.roles]
                     if payload.kind == "pairing" else [])
            if role not in roles:
                continue
        results.append(summary(row, payload))
    start = (page - 1) * page_size
    return {"items": results[start:start + page_size], "total": len(results), "page": page, "page_size": page_size}


@router.get("/export")
def export_typography(db: DbSession, _: AdminUser):
    return export_catalogue(db)


@router.post("/import")
def import_typography(document: CatalogueTransfer, db: DbSession, actor: AdminUser):
    try:
        return import_catalogue(db, document, actor)
    except (TypographyError, ValueError) as error:
        raise HTTPException(422, str(error)) from None


@router.get("/{record_id}")
def get_typography(record_id: str, db: DbSession, _: AdminUser):
    row = db.get(DesignIntelligenceRecord, record_id)
    if not row or row.domain not in TYPOGRAPHY_DOMAINS.values():
        raise HTTPException(404, "Typography record not found")
    payload = _payload(row)
    return {**summary(row, payload), "payload": payload.model_dump(mode="json"), "source_id": row.source_id}
