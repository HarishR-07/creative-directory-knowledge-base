"""Validated proposals and approved-only read views over design intelligence."""
from collections import defaultdict
from hashlib import sha256
import json

from sqlalchemy import select

from app.models import AuditLog, DesignIntelligenceRecord, Source
from app.review_service import CONFIRMATIONS, TRANSITIONS, _url
from app.visual_intelligence.contracts import (
    Candidate, Domain, Evidence, VisualPayload, parse_payload,
)


def projection(payload: VisualPayload):
    data = payload.model_dump(mode="json")
    return {"visual": data, "summary": payload.summary, "evidence_type": "visual_knowledge",
            "limitations": "; ".join(payload.provenance.limitations),
            "source_urls": [str(s.url) for s in payload.provenance.sources],
            "source_locator": payload.provenance.sources[0].locator}


def parse_record(row):
    if not isinstance(row.record_data, dict) or "visual" not in row.record_data:
        raise ValueError("Legacy record has no typed visual payload")
    payload = parse_payload(row.record_data["visual"])
    if payload.domain != row.domain or payload.name != row.title or projection(payload) != row.record_data:
        raise ValueError("Visual record envelope mismatch")
    return payload


def validate_record(db, row, *, approval=False, lookup=None):
    payload = parse_record(row)
    get = lookup or db.get
    source = get(Source, row.source_id) if row.source_id else None
    if not source or _url(source.url) != _url(str(payload.provenance.sources[0].url)):
        raise ValueError("Linked source must match the primary citation")
    if approval and not any(c.basis not in {"unknown"} for c in payload.provenance.claims):
        raise ValueError("A reviewed claim is required")
    for ref, domain in payload.references():
        target = get(DesignIntelligenceRecord, ref)
        if ref == row.id or not target or target.domain != domain:
            raise ValueError("Invalid visual reference")
        target_payload = parse_record(target)
        payload.validate_link(target_payload)
        if approval and target.review_status != "approved":
            raise ValueError("Referenced visual records must be approved")
    return payload


def ensure_no_dependents(db, record_id):
    for row in db.scalars(select(DesignIntelligenceRecord).where(
        DesignIntelligenceRecord.domain.in_([d.value for d in Domain]),
        DesignIntelligenceRecord.review_status == "approved",
    )):
        if any(ref == record_id for ref, _ in parse_record(row).references()):
            raise ValueError("Archive approved visual dependents first")


def create_proposal(db, data, source_id, actor):
    payload = parse_payload(data)
    if not actor.strip():
        raise ValueError("Reviewer identity required")
    row = DesignIntelligenceRecord(domain=payload.domain.value, title=payload.name,
        normalized_title=" ".join(payload.name.casefold().split()), record_data=projection(payload),
        source_id=source_id, review_status="pending_review")
    validate_record(db, row)
    try:
        db.add(row)
        db.flush()
        db.add(AuditLog(actor=actor, action="design_intelligence_record.created",
                        entity_type="design_intelligence_record", entity_id=row.id,
                        details={"status": "pending_review", "schema_version": payload.schema_version}))
        db.commit()
    except Exception:
        db.rollback()
        raise
    return row


def approved_snapshot(db, domains):
    """Read a single snapshot without autoflush. Require latest valid human attestation."""
    requested = {d.value for d in domains}
    r, a, s = DesignIntelligenceRecord, AuditLog, Source
    from sqlalchemy import and_
    with db.no_autoflush:
        joined = list(db.execute(select(r.id, r.domain, r.title, r.record_data, r.source_id,
            r.review_status, s.id.label("sid"), s.url, a.id.label("aid"), a.actor, a.created_at, a.details)
            .select_from(r).outerjoin(s, s.id == r.source_id).outerjoin(a, and_(
                a.entity_id == r.id, a.entity_type == "design_intelligence_record",
                a.action == "design_intelligence_record.reviewed"))
            .where(r.domain.in_([d.value for d in Domain]), r.review_status == "approved")).mappings())
    from types import SimpleNamespace
    rows, sources, events = {}, {}, defaultdict(list)
    for item in joined:
        rows[item.id] = SimpleNamespace(**{k: item[k] for k in
            ("id", "domain", "title", "record_data", "source_id", "review_status")})
        if item.sid:
            sources[item.sid] = SimpleNamespace(id=item.sid, url=item.url)
        if item.aid:
            events[item.id].append(item)
    valid = {}
    for key, row in rows.items():
        history = events[key]
        if not history:
            continue
        latest = [e for e in history if e.created_at == max(x.created_at for x in history)]
        if len(latest) != 1:
            continue
        event, details = latest[0], latest[0].details
        if (not event.actor or not isinstance(details, dict) or details.get("new_status") != "approved"
            or not isinstance(details.get("previous_status"), str)
            or "approved" not in TRANSITIONS.get(details["previous_status"], set())
            or not isinstance(details.get("note"), str) or len(details["note"].strip()) < 8
            or not isinstance(details.get("confirmations"), dict)
            or not all(details["confirmations"].get(k) is True for k in CONFIRMATIONS)):
            continue
        valid[key] = row
    def lookup(model, key):
        return (sources if model is Source else valid).get(key)
    while True:
        invalid = []
        for key, row in valid.items():
            try:
                validate_record(db, row, approval=True, lookup=lookup)
            except (ValueError, TypeError, KeyError, AttributeError):
                invalid.append(key)
        if not invalid:
            break
        for key in invalid:
            valid.pop(key)
    return {key: row for key, row in valid.items() if row.domain in requested}


def evidence_for(record_id, payload):
    sources = {s.key: s for s in payload.provenance.sources}
    return [Evidence(id="ev-" + sha256((record_id + ":" + c.path).encode()).hexdigest(),
        record_id=record_id, path=c.path, basis=c.basis,
        sources=[sources[k] for k in c.source_keys], confidence=c.confidence)
        for c in payload.provenance.claims]


def retrieve(db, domains):
    return [(row.id, parse_record(row), evidence_for(row.id, parse_record(row)))
            for row in sorted(approved_snapshot(db, domains).values(), key=lambda r: (r.domain, r.id))]
