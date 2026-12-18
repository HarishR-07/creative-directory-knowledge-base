"""Database-aware validation and pending creation for typed typography records."""

import json
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import AuditLog, DesignIntelligenceRecord, Source
from app.typography_schemas import (
    ClassificationPayload, FontFamilyPayload, PairingPayload, RolePayload, SystemPayload,
    TYPOGRAPHY_ADAPTER, TYPOGRAPHY_DOMAINS, canonical_family_name, parse_record_data,
    record_data_projection,
)

DOMAIN_KINDS = {domain: kind for kind, domain in TYPOGRAPHY_DOMAINS.items()}


class TypographyError(ValueError):
    pass


def _parse(data):
    try:
        return parse_record_data(data)
    except (ValueError, TypeError, AttributeError) as error:
        raise TypographyError("Invalid typography payload: " + str(error)) from error


def _records(db, kind):
    return db.scalars(select(DesignIntelligenceRecord).where(
        DesignIntelligenceRecord.domain == TYPOGRAPHY_DOMAINS[kind]
    )).all()


def _payload(record):
    payload = _parse(record.record_data)
    if TYPOGRAPHY_DOMAINS[payload.kind] != record.domain:
        raise TypographyError("Typography domain and payload kind disagree")
    return payload


def _family_references(payload):
    if isinstance(payload, PairingPayload):
        return [(member.family_id, None) for member in [payload.primary, payload.secondary, *payload.additional]]
    styles = [payload.style] if isinstance(payload, RolePayload) else payload.roles if isinstance(payload, SystemPayload) else []
    return [(style.family_id, style) for style in styles if style.family_id]


def _classification_refs(payload):
    if isinstance(payload, FontFamilyPayload):
        return payload.classifications
    if isinstance(payload, ClassificationPayload) and payload.parent_code:
        return [payload.parent_code]
    return []


def validate_typography_record(db: Session, *, domain: str, title: str, data: dict,
                               source_id: str | None, record_id: str | None = None,
                               for_approval: bool = False, catalogue=None):
    """Validate identity, source linkage and references without changing the database."""
    if domain not in DOMAIN_KINDS:
        raise TypographyError("Unknown typography domain")
    payload = _parse(data)
    if TYPOGRAPHY_DOMAINS[payload.kind] != domain:
        raise TypographyError("Typography domain and payload kind disagree")
    from app.review_service import _url
    # The read-only M18 adapter can supply a preloaded, validated snapshot.
    lookup = catalogue.get if catalogue is not None else db.get
    records = catalogue.records if catalogue is not None else lambda kind: _records(db, kind)
    source = lookup(Source, source_id) if source_id else None
    if not source or not _url(source.url) or _url(source.url) != _url(str(payload.provenance.sources[0].url)):
        raise TypographyError("The linked source must match the first provenance citation")
    if not title.strip() or len(title.strip()) > 240 or len(canonical_family_name(title)) > 240:
        raise TypographyError("A record title of at most 240 characters is required")
    if for_approval and payload.provenance.basis in {"ai_draft", "hypothesis"}:
        raise TypographyError("Drafts and hypotheses require researched or editorial classification before approval")
    if for_approval:
        sources = {source.key: source for source in payload.provenance.sources}
        for claim in payload.provenance.claims:
            required_kind = {
                "official_documentation": {"official_documentation", "official_license"},
                "published_research": {"published_research"},
                "professional_observation": {"professional_observation"},
            }.get(claim.basis)
            if required_kind and not any(sources[key].source_kind in required_kind for key in claim.source_keys):
                raise TypographyError("Claim citation type does not support its basis: " + claim.field_path)
        required_paths = ["canonical_name", *(f"assets.{i}" for i in range(len(payload.assets)))] \
            if isinstance(payload, FontFamilyPayload) else {
                "classification": ["label"], "pairing": ["compatibility_rationale"],
                "role": ["style"], "system": ["roles"],
            }[payload.kind]
        for path in required_paths:
            claims = [claim for claim in payload.provenance.claims
                      if path == claim.field_path or path.startswith(claim.field_path + ".")]
            if not any(claim.basis not in {"hypothesis", "ai_draft"} for claim in claims):
                raise TypographyError("Approval requires a reviewed claim for " + path)
            if path.startswith("assets."):
                asset = payload.assets[int(path.split(".")[1])]
                if not any(claim.basis == "official_documentation" and any(
                    key in asset.source_keys and sources[key].source_kind == "official_documentation"
                    for key in claim.source_keys
                ) for claim in claims):
                    raise TypographyError("Asset approval requires its official documentation claim: " + path)
        if isinstance(payload, PairingPayload) and payload.judgment_basis == "hypothesis":
            raise TypographyError("Evaluate a hypothetical pairing before approval")

    others = [row for row in records(payload.kind) if row.id != record_id]
    normalized = canonical_family_name(title)
    if any(canonical_family_name(row.title) == normalized for row in others):
        raise TypographyError("Duplicate typography title")
    if isinstance(payload, FontFamilyPayload):
        if normalized != canonical_family_name(payload.canonical_name):
            raise TypographyError("Family title must match its canonical name")
        names = {canonical_family_name(name) for name in [payload.canonical_name, *payload.aliases]}
        for row in others:
            other = _payload(row)
            if names & {canonical_family_name(name) for name in [other.canonical_name, *other.aliases]}:
                raise TypographyError("Duplicate family name or alias")
    if isinstance(payload, ClassificationPayload):
        if record_id:
            existing = lookup(DesignIntelligenceRecord, record_id)
            if existing and _payload(existing).code != payload.code:
                raise TypographyError("Classification codes cannot be changed")
        if any(_payload(row).code == payload.code for row in others):
            raise TypographyError("Duplicate classification code")
    if isinstance(payload, PairingPayload):
        def signature(pair):
            return tuple(sorted((member.family_id, tuple(sorted(member.roles)))
                                for member in [pair.primary, pair.secondary, *pair.additional]))
        if any(signature(_payload(row)) == signature(payload) for row in others):
            raise TypographyError("Duplicate pairing relationship")

    classifications = {}
    for row in records("classification"):
        if row.id == record_id:
            continue
        item = _payload(row)
        if item.code in classifications:
            raise TypographyError("Duplicate stored classification code")
        classifications[item.code] = (item, row.review_status)
    if isinstance(payload, ClassificationPayload):
        classifications[payload.code] = (payload, "approved" if for_approval else "pending_review")
    for code in _classification_refs(payload):
        if code not in classifications:
            raise TypographyError("Unknown classification: " + code)
        if for_approval and classifications[code][1] != "approved":
            raise TypographyError("Classification must be approved: " + code)
        seen = set()
        cursor = code
        while cursor:
            if cursor in seen:
                raise TypographyError("Classification parent cycle")
            seen.add(cursor)
            if cursor not in classifications:
                raise TypographyError("Unknown classification parent: " + cursor)
            if for_approval and classifications[cursor][1] != "approved":
                raise TypographyError("Classification ancestors must be approved: " + cursor)
            cursor = classifications[cursor][0].parent_code

    for family_id, style in _family_references(payload):
        row = lookup(DesignIntelligenceRecord, family_id)
        if not row or row.domain != TYPOGRAPHY_DOMAINS["font_family"]:
            raise TypographyError("Reference must identify a font family: " + family_id)
        family = _payload(row)
        if for_approval and row.review_status != "approved":
            raise TypographyError("Referenced font family must be approved: " + family_id)
        if style:
            def supports(asset):
                axis = next((a for a in asset.axes if a.tag == "wght"), None)
                return style.style in asset.styles and (style.weight in asset.weights or
                       bool(axis and axis.minimum <= style.weight <= axis.maximum))
            if not any(supports(asset) for asset in family.assets):
                raise TypographyError("Role weight or style is unavailable in the referenced family")
    return payload


def validate_record(db, record, *, for_approval=False, data=None, source_id=None):
    return validate_typography_record(db, domain=record.domain, title=record.title,
        data=record.record_data if data is None else data,
        source_id=record.source_id if source_id is None else source_id,
        record_id=record.id, for_approval=for_approval)


def ensure_no_approved_dependents(db, record):
    """Keep approved references valid when a dependency is archived."""
    payload = _payload(record)
    for kind in TYPOGRAPHY_DOMAINS:
        for row in _records(db, kind):
            if row.id == record.id or row.review_status != "approved":
                continue
            other = _payload(row)
            if any(family_id == record.id for family_id, _ in _family_references(other)):
                raise TypographyError("Archive approved typography dependents first")
            if isinstance(payload, ClassificationPayload) and payload.code in _classification_refs(other):
                raise TypographyError("Archive approved typography dependents first")


def create_typography_record(db: Session, *, title: str, payload: dict, source_id: str, actor: str,
                             record_id: str | None = None, commit: bool = True):
    """Create a validated pending record and its audit event in one transaction."""
    if not isinstance(actor, str) or not actor.strip():
        raise TypographyError("Creator identity is required")
    try:
        if record_id is not None:
            try:
                if str(UUID(record_id)) != record_id or db.get(DesignIntelligenceRecord, record_id):
                    raise ValueError()
            except (ValueError, TypeError, AttributeError):
                raise TypographyError("Invalid or duplicate record ID") from None
        try:
            typed = TYPOGRAPHY_ADAPTER.validate_json(json.dumps(payload))
        except (ValueError, TypeError) as error:
            raise TypographyError("Invalid typography payload: " + str(error)) from error
        domain = TYPOGRAPHY_DOMAINS[typed.kind]
        data = record_data_projection(typed)
        validate_typography_record(db, domain=domain, title=title, data=data, source_id=source_id)
        row = DesignIntelligenceRecord(domain=domain, title=title.strip(),
            normalized_title=canonical_family_name(title), record_data=data,
            source_id=source_id, review_status="pending_review")
        if record_id is not None:
            row.id = record_id
        db.add(row)
        db.flush()
        db.add(AuditLog(actor=actor, action="design_intelligence_record.created",
            entity_type="design_intelligence_record", entity_id=row.id,
            details={"domain": domain, "new_status": "pending_review"}))
        if commit:
            db.commit()
        else:
            db.flush()
        return row
    except IntegrityError as error:
        db.rollback()
        raise TypographyError("Duplicate or invalid typography record") from error
    except Exception:
        db.rollback()
        raise
