"""Atomic, validated transfer of typography records. Imports always start pending."""
from hashlib import sha256
import json
from typing import Literal

from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import DesignIntelligenceRecord, Source
from app.typography_catalogue import TypographyError, create_typography_record, _payload
from app.typography_schemas import StrictModel, RecordId, TYPOGRAPHY_ADAPTER, record_data_projection


class TransferRecord(StrictModel):
    id: RecordId
    title: str = Field(min_length=1, max_length=240)
    payload: dict


class CatalogueTransfer(StrictModel):
    schema_version: Literal["typography-catalogue.v1"]
    records: list[TransferRecord] = Field(min_length=1, max_length=500)


def import_catalogue(db: Session, document: CatalogueTransfer, actor: str):
    """Create missing records in dependency order, rolling back the entire batch on error.

    Identical IDs are skipped without changing their content or review status.
    """
    try:
        if len({item.id for item in document.records}) != len(document.records):
            raise TypographyError("Duplicate transfer record IDs")
        items = [(item, TYPOGRAPHY_ADAPTER.validate_json(json.dumps(item.payload))) for item in document.records]
        order = {"classification": 0, "font_family": 1, "role": 2, "pairing": 3, "system": 4}
        # Parent classifications may appear after children in a transfer.
        items.sort(key=lambda pair: order[pair[1].kind])
        result = {"created": [], "unchanged": []}
        while items:
            progress = False
            deferred = []
            for item, payload in items:
                if payload.kind == "classification" and payload.parent_code:
                    from app.typography_catalogue import _records
                    existing_codes = {_payload(row).code for row in _records(db, "classification")}
                    if payload.parent_code not in existing_codes:
                        deferred.append((item, payload))
                        continue
                existing = db.get(DesignIntelligenceRecord, item.id)
                if existing:
                    if existing.title != item.title or existing.record_data != record_data_projection(payload):
                        raise TypographyError("Transfer conflicts with existing record: " + item.id)
                    result["unchanged"].append(item.id)
                    progress = True
                    continue
                url = str(payload.provenance.sources[0].url)
                source = db.scalars(select(Source).where(Source.url == url).order_by(Source.id)).first()
                if source is None:
                    source = Source(name="Typography " + sha256(url.encode()).hexdigest(),
                                    url=url, source_type="other",
                                    last_verified_date=payload.provenance.sources[0].checked_on)
                    db.add(source)
                    db.flush()
                create_typography_record(db, title=item.title, payload=item.payload, source_id=source.id,
                                         actor=actor, record_id=item.id, commit=False)
                result["created"].append(item.id)
                progress = True
            if deferred and not progress:
                raise TypographyError("Unresolved classification parent or cycle")
            items = deferred
        db.commit()
        return result
    except Exception:
        db.rollback()
        raise


def export_catalogue(db: Session):
    from app.typography_schemas import TYPOGRAPHY_DOMAINS
    rows = db.scalars(select(DesignIntelligenceRecord).where(
        DesignIntelligenceRecord.domain.in_(TYPOGRAPHY_DOMAINS.values())
    ).order_by(DesignIntelligenceRecord.domain, DesignIntelligenceRecord.title)).all()
    return {"schema_version": "typography-catalogue.v1", "records": [
        {"id": row.id, "title": row.title, "payload": _payload(row).model_dump(mode="json")} for row in rows
    ]}
