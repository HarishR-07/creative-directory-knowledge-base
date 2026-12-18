"""Read-only, approved-only M18 catalogue reader. No recommendation policy."""
from collections import defaultdict
from datetime import datetime, timezone
from hashlib import sha256
import json
from types import SimpleNamespace
from typing import Annotated, Literal

from pydantic import Field, model_validator
from sqlalchemy import and_, select

from app.models import AuditLog, DesignIntelligenceRecord, Source
from app.review_service import CONFIRMATIONS, TRANSITIONS
from app.typography_catalogue import (
    TypographyError, _family_references, _payload, validate_typography_record,
)
from app.typography_schemas import (
    ClassificationPayload, FontAsset, FontFamilyPayload, PairingPayload, RolePayload,
    SystemPayload, TypographyPayload, TYPOGRAPHY_DOMAINS, canonical_family_name,
)
from app.typography_intelligence.contracts import (
    ApprovedReference, AttributionCheck, Contract, EvidenceItem, Language, LicenseCheck,
    RecordKind, RecommendationResponse, Script,
)
from app.typography_intelligence.policy import EvidenceClass, PermissionDimension, PermissionState, RecommendationStatus
from app.typography_schemas import Code, RecordId, Role, Style

Match = Literal["match", "no_match", "unknown"]
Availability = Literal["documented_reference", "unknown"]


class CatalogueQuery(Contract):
    kinds: list[RecordKind] = Field(default_factory=lambda: list(TYPOGRAPHY_DOMAINS), min_length=1, max_length=5)
    family_id: RecordId | None = None
    family_name: str | None = Field(default=None, min_length=1, max_length=240)
    classification: Code | None = None
    classification_axis: Literal["form", "usage", "construction", "other"] | None = None
    characteristic_dimension: Literal["formality", "personality", "density", "construction", "contrast",
        "proportions", "x_height", "distinctiveness", "display_suitability", "text_suitability"] | None = None
    characteristic_value: str | None = Field(default=None, min_length=1, max_length=120)
    usage: Code | None = None
    style: Style | None = None
    weight: Annotated[int, Field(strict=True, ge=1, le=1000)] | None = None
    font_kind: Literal["static", "variable"] | None = None
    axis: Annotated[str, Field(pattern=r"^[A-Za-z0-9]{4}$")] | None = None
    optical_sizing: bool | None = None
    script: Script | None = None
    language: Language | None = None
    format: Literal["ttf", "otf", "woff", "woff2", "other", "unknown"] | None = None
    availability: Availability | None = None
    permission: PermissionDimension | None = None
    permission_state: PermissionState | None = None
    role: Role | None = None
    pairing_family_id: RecordId | None = None
    scale: Literal["fixed", "modular", "fluid"] | None = None
    page: Annotated[int, Field(strict=True, ge=1)] = 1
    page_size: Annotated[int, Field(strict=True, ge=1, le=100)] = 25

    @model_validator(mode="after")
    def consistent(self):
        if len(set(self.kinds)) != len(self.kinds):
            raise ValueError("Duplicate record kinds")
        if (self.permission is None) != (self.permission_state is None):
            raise ValueError("Permission and permission_state must be supplied together")
        if self.characteristic_value and not self.characteristic_dimension:
            raise ValueError("A characteristic value requires its dimension")
        return self


class ReviewAttestation(Contract):
    audit_id: RecordId
    reviewer: str
    reviewed_at: datetime
    note: str


class RetrievedRecord(Contract):
    reference: ApprovedReference
    title: str
    source_id: RecordId
    review: ReviewAttestation
    payload: TypographyPayload
    evidence: list[EvidenceItem]


class CatalogueItem(Contract):
    record: RetrievedRecord
    related_families: list[RetrievedRecord] = Field(default_factory=list)
    matching_assets: list[FontAsset] = Field(default_factory=list)
    asset_licenses: list["AssetLicense"] = Field(default_factory=list)


class AssetLicense(Contract):
    asset_key: str
    permissions: list[LicenseCheck]
    attribution: AttributionCheck
    other_restrictions: list[str]


CatalogueItem.model_rebuild()


class CatalogueResult(Contract):
    schema_version: Literal["typography_catalogue.v1"] = "typography_catalogue.v1"
    status: Literal["available", "no_matches", "insufficient_approved_knowledge"]
    fingerprint: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    items: list[CatalogueItem]
    total: int
    unknown_count: int
    page: int
    page_size: int
    insufficient: RecommendationResponse | None = None

    @model_validator(mode="after")
    def consistent(self):
        if self.status == "insufficient_approved_knowledge":
            if not self.insufficient or self.insufficient.status != RecommendationStatus.INSUFFICIENT_KNOWLEDGE:
                raise ValueError("Insufficient knowledge requires a Stage A response")
        elif self.insufficient is not None:
            raise ValueError("Unexpected insufficient-knowledge response")
        if self.status != "available" and (self.items or self.total):
            raise ValueError("Empty results cannot contain records")
        return self


class _Snapshot:
    def __init__(self, rows, sources):
        self.rows = {row.id: row for row in rows}
        self.sources = {source.id: source for source in sources}

    def get(self, model, key):
        return (self.sources if model is Source else self.rows).get(key)

    def records(self, kind):
        return [r for r in self.rows.values() if r.domain == TYPOGRAPHY_DOMAINS[kind]]


def _load(db):
    # One statement gives the records, sources and review events a common read view.
    # Column projections avoid stale identity-map objects and never flush caller changes.
    r, s, a = DesignIntelligenceRecord, Source, AuditLog
    with db.no_autoflush:
        joined = list(db.execute(select(
            r.id, r.domain, r.title, r.record_data, r.source_id, r.review_status,
            s.id.label("linked_source_id"), s.url.label("source_url"),
            a.id.label("audit_id"), a.actor, a.created_at, a.details,
        ).select_from(r).outerjoin(s, s.id == r.source_id).outerjoin(a, and_(
            a.entity_id == r.id, a.entity_type == "design_intelligence_record",
            a.action == "design_intelligence_record.reviewed",
        )).where(r.domain.in_(TYPOGRAPHY_DOMAINS.values()), r.review_status == "approved")).mappings())
    rows_by_id, sources_by_id = {}, {}
    by_id = defaultdict(list)
    for item in joined:
        rows_by_id[item.id] = SimpleNamespace(**{key: item[key] for key in (
            "id", "domain", "title", "record_data", "source_id", "review_status")})
        if item.linked_source_id:
            sources_by_id[item.linked_source_id] = SimpleNamespace(id=item.linked_source_id, url=item.source_url)
        if item.audit_id:
            by_id[item.id].append(SimpleNamespace(id=item.audit_id, actor=item.actor,
                created_at=item.created_at, details=item.details))
    rows, sources = list(rows_by_id.values()), list(sources_by_id.values())
    reviews = {}
    for row in rows:
        history = by_id[row.id]
        if not history:
            continue
        latest_time = max(e.created_at for e in history)
        latest = [e for e in history if e.created_at == latest_time]
        # Ambiguous simultaneous decisions cannot establish approval.
        if len(latest) != 1:
            continue
        event = latest[0]
        d = event.details
        if (not isinstance(d, dict) or d.get("new_status") != "approved" or
            not isinstance(d.get("previous_status"), str) or
            "approved" not in TRANSITIONS.get(d["previous_status"], set())):
            continue
        confirmations = d.get("confirmations")
        if not isinstance(confirmations, dict) or not all(confirmations.get(k) is True for k in CONFIRMATIONS):
            continue
        if not isinstance(event.actor, str) or not event.actor.strip() or not isinstance(d.get("note"), str) or len(d["note"].strip()) < 8:
            continue
        try:
            stamp = event.created_at
            if stamp.tzinfo is None:
                stamp = stamp.replace(tzinfo=timezone.utc)
            reviews[row.id] = ReviewAttestation(audit_id=event.id, reviewer=event.actor,
                reviewed_at=stamp, note=d["note"])
        except ValueError:
            continue

    # Parse before cross-record validation so malformed legacy rows cannot poison other records.
    candidates = []
    for row in rows:
        if row.id not in reviews:
            continue
        try:
            _payload(row)
            candidates.append(row)
        except (TypographyError, ValueError, TypeError, AttributeError, KeyError):
            continue
    snapshot = _Snapshot(candidates, sources)
    # Remove invalid dependencies to a fixed point, including classification ancestors.
    while True:
        invalid = set()
        for row in snapshot.rows.values():
            try:
                validate_typography_record(None, domain=row.domain, title=row.title, data=row.record_data,
                    source_id=row.source_id, record_id=row.id, for_approval=True, catalogue=snapshot)
                ApprovedReference(record_id=row.id, kind=_payload(row).kind, review_status="approved")
                if not row.source_id:
                    invalid.add(row.id)
                else:
                    from app.typography_schemas import RecordId
                    from pydantic import TypeAdapter
                    TypeAdapter(RecordId).validate_python(row.source_id)
            except (TypographyError, ValueError, TypeError, AttributeError, KeyError, OverflowError):
                invalid.add(row.id)
        if not invalid:
            break
        for key in invalid:
            snapshot.rows.pop(key, None)
    return snapshot, {key: review for key, review in reviews.items() if key in snapshot.rows}


def _evidence(row, payload):
    result = []
    citations = {s.key: s for s in payload.provenance.sources}
    for claim in payload.provenance.claims:
        sources = [citations[key] for key in claim.source_keys]
        if claim.basis in {"hypothesis", "ai_draft"}:
            classification = EvidenceClass.UNKNOWN
        elif claim.basis == "editorial_judgment":
            classification = EvidenceClass.CONTEXTUAL_JUDGMENT
        elif claim.basis in {"official_documentation", "published_research", "professional_observation"} and any(
            s.checked_on and s.source_kind in (
                {"official_documentation", "official_license"} if claim.basis == "official_documentation" else {claim.basis}
            ) for s in sources):
            classification = EvidenceClass.VERIFIED_FACT
        else:
            classification = EvidenceClass.APPROVED_KNOWLEDGE
        key = "claim-" + sha256((row.id + ":" + claim.field_path).encode()).hexdigest()
        parts = claim.field_path.split(".")
        asset_key = None
        capabilities = []
        if isinstance(payload, FontFamilyPayload) and len(parts) >= 2 and parts[0] == "assets" and parts[1].isdigit():
            asset_key = payload.assets[int(parts[1])].key
            capability = {"weights": "weights", "styles": "styles", "axes": "axes",
                          "coverage": "coverage", "licensing": "licensing",
                          "asset_reference": "availability", "official_source": "availability"}.get(parts[2] if len(parts) > 2 else "")
            if capability:
                capabilities.append(capability)
        result.append(EvidenceItem(id=key, classification=classification,
            statement=claim.field_path, record_id=row.id, record_kind=payload.kind, review_status="approved",
            claim_path=claim.field_path, asset_key=asset_key, capabilities=capabilities,
            sources=sources, confidence=claim.confidence,
            limitations=payload.provenance.limitations))
    return result


def _asset_licenses(row, payload):
    """Project recorded terms into Stage A checks without asserting use eligibility."""
    if not isinstance(payload, FontFamilyPayload):
        return [], []
    citations = {s.key: s for s in payload.provenance.sources}
    evidence, licenses = [], []
    for index, asset in enumerate(payload.assets):
        def proof(path, keys):
            if not keys:
                return []
            sources = [citations[k] for k in keys]
            key = "license-" + sha256((row.id + ":" + path).encode()).hexdigest()
            evidence.append(EvidenceItem(id=key, classification=EvidenceClass.VERIFIED_FACT,
                statement=path, record_id=row.id, record_kind=payload.kind, review_status="approved",
                claim_path=path, asset_key=asset.key, capabilities=["licensing"], sources=sources,
                limitations=payload.provenance.limitations))
            return [key]
        checks = []
        for dimension in PermissionDimension:
            permission = getattr(asset.licensing, dimension.value)
            path = f"assets.{index}.licensing.{dimension.value}"
            # Unknown terms do not acquire factual evidence through their source keys.
            ids = proof(path, permission.source_keys) if permission.state != "unknown" else []
            checks.append(LicenseCheck(dimension=dimension, state=permission.state,
                evidence_ids=ids, restrictions=permission.restrictions))
        attribution = asset.licensing.attribution
        ids = proof(f"assets.{index}.licensing.attribution", attribution.source_keys) if attribution.state != "unknown" else []
        licenses.append(AssetLicense(asset_key=asset.key, permissions=checks,
            attribution=AttributionCheck(state=attribution.state, evidence_ids=ids, instructions=attribution.instructions),
            other_restrictions=asset.licensing.other_restrictions))
    return evidence, licenses


def _combine(checks):
    return "no_match" if "no_match" in checks else "unknown" if "unknown" in checks else "match"


def _asset_match(asset, q):
    checks = []
    for wanted, actual in ((q.font_kind, asset.kind), (q.format, asset.format)):
        if wanted is not None:
            checks.append("unknown" if actual == "unknown" else "match" if wanted == actual else "no_match")
    if q.style is not None:
        checks.append("match" if q.style in asset.styles else "no_match")
    if q.weight is not None:
        axis = next((a for a in asset.axes if a.tag == "wght"), None)
        checks.append("match" if q.weight in asset.weights or axis and axis.minimum <= q.weight <= axis.maximum else "no_match")
    if q.axis is not None:
        checks.append("match" if any(a.tag == q.axis for a in asset.axes) else "no_match")
    if q.optical_sizing is not None:
        checks.append("unknown" if asset.optical_sizing is None else
                      "match" if asset.optical_sizing == q.optical_sizing else "no_match")
    if q.script or q.language:
        entries = [c for c in asset.coverage if not q.script or c.script == q.script]
        if any(c.coverage == "documented" and (not q.language or q.language in c.languages) for c in entries):
            checks.append("match")
        else:
            # Coverage lists are not exhaustive, and partial coverage cannot prove support.
            checks.append("unknown")
    if q.availability is not None:
        actual = "documented_reference" if asset.asset_reference and asset.official_source else "unknown"
        checks.append("match" if q.availability == actual else "unknown")
    if q.permission:
        actual = getattr(asset.licensing, q.permission.value).state
        checks.append("match" if actual == q.permission_state.value else
                      "unknown" if actual == "unknown" else "no_match")
    return _combine(checks)


def _classification_codes(payload, classes):
    codes = set()
    pending = list(payload.classifications) if isinstance(payload, FontFamilyPayload) else (
        [payload.code] if isinstance(payload, ClassificationPayload) else [])
    while pending:
        code = pending.pop()
        if code in codes:
            continue
        codes.add(code)
        parent = classes.get(code)
        if parent and parent.parent_code:
            pending.append(parent.parent_code)
    return codes


def _match(row, payload, q, classes):
    checks = []
    assets = []
    asset_filters = any(getattr(q, k) is not None for k in (
        "style", "weight", "font_kind", "axis", "optical_sizing", "script", "language",
        "format", "availability", "permission"))
    family_filters = q.family_id or q.family_name or q.characteristic_dimension
    if family_filters and not isinstance(payload, FontFamilyPayload):
        checks.append("no_match")
    if isinstance(payload, FontFamilyPayload):
        if q.family_id:
            checks.append("match" if row.id == q.family_id else "no_match")
        if q.family_name:
            name = canonical_family_name(q.family_name)
            checks.append("match" if any(name in canonical_family_name(n) for n in
                [payload.canonical_name, *payload.aliases]) else "no_match")
        if q.characteristic_dimension:
            found = [c for c in payload.characteristics if c.dimension == q.characteristic_dimension]
            possible = [c for c in found if not q.characteristic_value or
                        canonical_family_name(c.value) == canonical_family_name(q.characteristic_value)]
            checks.append("unknown" if not found else "match" if any(c.basis != "hypothesis" for c in possible)
                          else "unknown" if possible else "no_match")
        states = [(asset, _asset_match(asset, q)) for asset in payload.assets]
        assets = [asset for asset, state in states if state == "match"]
        if asset_filters:
            checks.append("match" if assets else "unknown" if any(state == "unknown" for _, state in states) else "no_match")
    elif asset_filters:
        checks.append("no_match")
    if q.classification:
        checks.append("match" if q.classification in _classification_codes(payload, classes) else "no_match")
    if q.classification_axis:
        axis_codes = _classification_codes(payload, classes)
        checks.append("match" if any(classes[c].classification_axis == q.classification_axis for c in axis_codes if c in classes) else "no_match")
    if q.usage:
        values = payload.intended_usage if isinstance(payload, FontFamilyPayload) else (
            payload.suitable_contexts if isinstance(payload, PairingPayload) else
            payload.intended_contexts if isinstance(payload, SystemPayload) else [])
        checks.append("match" if q.usage in values else "no_match")
    if q.role:
        roles = ([payload.style.role] if isinstance(payload, RolePayload) else
                 [r.role for r in payload.roles] if isinstance(payload, SystemPayload) else
                 [role for member in [payload.primary, payload.secondary, *payload.additional] for role in member.roles]
                 if isinstance(payload, PairingPayload) else [])
        checks.append("match" if q.role in roles else "no_match")
    if q.pairing_family_id:
        members = [payload.primary, payload.secondary, *payload.additional] if isinstance(payload, PairingPayload) else []
        checks.append("match" if any(m.family_id == q.pairing_family_id for m in members) else "no_match")
    if q.scale:
        checks.append("match" if isinstance(payload, SystemPayload) and payload.scale == q.scale else "no_match")
    return _combine(checks), assets


def retrieve_catalogue(db, query: CatalogueQuery | None = None) -> CatalogueResult:
    """Read the current approved snapshot. Call with a SQLAlchemy session, without committing."""
    q = query or CatalogueQuery()
    snapshot, reviews = _load(db)
    payloads = {key: _payload(row) for key, row in snapshot.rows.items()}
    digest = sha256()
    for key in sorted(snapshot.rows):
        row = snapshot.rows[key]
        data = [key, row.domain, row.title, row.source_id, row.record_data, reviews[key].model_dump(mode="json")]
        digest.update(json.dumps(data, sort_keys=True, separators=(",", ":")).encode())
    fingerprint = digest.hexdigest()
    scoped = [r for r in snapshot.rows.values() if payloads[r.id].kind in q.kinds]
    if not scoped:
        return CatalogueResult(status="insufficient_approved_knowledge", fingerprint=fingerprint, items=[],
            total=0, unknown_count=0, page=q.page, page_size=q.page_size,
            insufficient=RecommendationResponse(status=RecommendationStatus.INSUFFICIENT_KNOWLEDGE,
                catalogue_fingerprint=fingerprint, rationale="No eligible approved typography records exist for the requested types.",
                reason_codes=["no-approved-knowledge"], missing_information=["Human review of eligible catalogue records is required."]))
    classes = {p.code: p for p in payloads.values() if isinstance(p, ClassificationPayload)}
    matches = []
    unknown = 0
    for row in scoped:
        state, assets = _match(row, payloads[row.id], q, classes)
        if state == "match":
            matches.append((row, assets))
        elif state == "unknown":
            unknown += 1
    matches.sort(key=lambda pair: (payloads[pair[0].id].kind, canonical_family_name(pair[0].title), pair[0].id))

    def render(key):
        row, payload = snapshot.rows[key], payloads[key]
        license_evidence, _ = _asset_licenses(row, payload)
        return RetrievedRecord(reference=ApprovedReference(record_id=key, kind=payload.kind, review_status="approved"),
            title=row.title, source_id=row.source_id, review=reviews[key], payload=payload,
            evidence=[*_evidence(row, payload), *license_evidence])

    start = (q.page - 1) * q.page_size
    items = []
    for row, assets in matches[start:start + q.page_size]:
        refs = sorted({key for key, _ in _family_references(payloads[row.id])})
        _, licenses = _asset_licenses(row, payloads[row.id])
        asset_keys = {a.key for a in assets}
        items.append(CatalogueItem(record=render(row.id), related_families=[render(key) for key in refs],
            matching_assets=assets, asset_licenses=[lic for lic in licenses if lic.asset_key in asset_keys]))
    return CatalogueResult(status="available" if matches else "no_matches", fingerprint=fingerprint,
        items=items, total=len(matches), unknown_count=unknown, page=q.page, page_size=q.page_size)
