"""Shared review decisions and evidence gates. Callers own authorization."""

from urllib.parse import urlsplit

from sqlalchemy.orm import Session

from app.knowledge_taxonomy import EVIDENCE_CLASSIFICATIONS
from app.models import (
    AuditLog, DesignIntelligenceRecord, IndustryProfile, KnowledgeItem,
    ReviewHistory, Source, Technology,
)
from app.schemas import ReviewDecision

REVIEW_MODELS = {
    "knowledge": KnowledgeItem,
    "design": DesignIntelligenceRecord,
    "technology": Technology,
    "industry": IndustryProfile,
}
ENTITY_NAMES = {
    "knowledge": "knowledge_item",
    "design": "design_intelligence_record",
    "technology": "technology",
    "industry": "industry_profile",
}
TRANSITIONS = {
    "draft": {"pending_review", "research_required", "rejected", "archived"},
    "pending_research": {"pending_review", "approved", "rejected", "research_required", "archived"},
    "pending_review": {"approved", "rejected", "research_required", "archived"},
    "research_required": {"pending_review", "rejected", "archived"},
    "rejected": {"pending_review", "archived"},
    "approved": {"archived"},
    "archived": {"pending_review"},
}
CONFIRMATIONS = (
    "source_inspected", "claim_supported", "classification_appropriate", "limitations_accurate",
)


class ReviewError(ValueError):
    def __init__(self, message: str, status_code: int = 422):
        super().__init__(message)
        self.status_code = status_code


def _url(value):
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = urlsplit(value.strip())
        if parsed.scheme not in {"https", "http"} or not parsed.hostname or parsed.username or parsed.password:
            return None
        _ = parsed.port
        return (parsed.scheme.lower(), parsed.netloc.lower(), parsed.path.rstrip("/"), parsed.query)
    except ValueError:
        return None


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _data(value):
    if not isinstance(value, dict):
        raise ReviewError("Structured evidence must be an object")
    return value


def _source(db, source_id):
    source = db.get(Source, source_id) if source_id else None
    if source is None or not _url(source.url):
        raise ReviewError("A linked source with a valid HTTP(S) URL is required")
    return source


def _cited_source(db, source_id, data):
    source = _source(db, source_id)
    urls = data.get("source_urls")
    if not isinstance(urls, list) or not any(_url(url) == _url(source.url) for url in urls if _url(url)):
        raise ReviewError("Cited URLs must include the linked source")
    if not _text(data.get("source_locator")):
        raise ReviewError("An item-level source locator is required")
    return source


def validate_evidence(db: Session, kind: str, record) -> None:
    """Validate traceability. Human attestations establish claim relevance and limitations."""
    if kind == "knowledge":
        if record.evidence_classification not in EVIDENCE_CLASSIFICATIONS:
            raise ReviewError("Assign a valid evidence classification before approval")
        if record.evidence_classification != "hypothesis":
            _source(db, record.source_id)
            if not _text(record.source_locator):
                raise ReviewError("A source locator is required before approval")
        return
    if kind == "design":
        from app.visual_intelligence.contracts import Domain
        if record.domain in {d.value for d in Domain}:
            from app.visual_intelligence.catalogue import validate_record as validate_visual
            try:
                validate_visual(db, record, approval=True)
            except (ValueError, TypeError, KeyError) as error:
                raise ReviewError(str(error)) from error
        from app.typography_catalogue import DOMAIN_KINDS, TypographyError, validate_record
        if record.domain in DOMAIN_KINDS:
            try:
                validate_record(db, record, for_approval=True)
            except TypographyError as error:
                raise ReviewError(str(error)) from error
        data = _data(record.record_data)
        if not _text(data.get("summary")) or not _text(data.get("evidence_type")) or not _text(data.get("limitations")):
            raise ReviewError("Design records require a summary, evidence type and limitations")
        if "draft" in data["evidence_type"].casefold() or data["evidence_type"].casefold() == "research_topic":
            raise ReviewError("Classify the researched claim before approving a draft or research topic")
        _cited_source(db, record.source_id, data)
        return
    if kind == "technology":
        data = _data(record.research_data)
        official = _url(record.official_documentation_url)
        if not official:
            raise ReviewError("A valid official documentation URL is required")
        _cited_source(db, record.source_id, data)
        if not any(_url(url) == official for url in data["source_urls"]):
            raise ReviewError("Research must cite the official documentation URL")
        if not all(_text(data.get(key)) for key in ("summary", "tradeoffs", "evidence_type")):
            raise ReviewError("Technology research requires a summary, tradeoffs and evidence type")
        return
    if kind == "industry":
        data = _data(record.profile_data)
        if not _text(data.get("scope")) or not _text(data.get("industry_category")):
            raise ReviewError("Industry profiles require a scope and industry category")
        patterns = data.get("decision_patterns")
        if not isinstance(patterns, list) or not patterns:
            raise ReviewError("Industry profiles require evidence-backed decision patterns")
        for pattern in patterns:
            if not isinstance(pattern, dict) or not all(_text(pattern.get(k)) for k in (
                "decision_category", "topic_terms", "recommendation", "rationale"
            )):
                raise ReviewError("Each industry pattern requires a category, topic, recommendation and rationale")
            ids = pattern.get("evidence_item_ids")
            if not isinstance(ids, list) or not ids or not all(_text(i) for i in ids):
                raise ReviewError("Each industry pattern requires knowledge references")
            from app.creative_engine.evidence import assess_evidence_relevance
            for item_id in ids:
                item = db.get(KnowledgeItem, item_id)
                if item is None or item.review_status != "approved" or item.evidence_classification == "hypothesis":
                    raise ReviewError("Industry references must identify approved, non-hypothesis knowledge")
                source = _source(db, item.source_id)
                assessment = assess_evidence_relevance({
                    "review_status": item.review_status, "evidence_classification": item.evidence_classification,
                    "source": {"url": source.url}, "source_locator": item.source_locator,
                    "title": item.title, "summary": item.summary, "details": item.details, "category": item.category,
                    "facets": {facet_type: [facet.value for facet in item.facets if facet.facet_type == facet_type]
                               for facet_type in {facet.facet_type for facet in item.facets}},
                }, decision_category=pattern["decision_category"], topic_terms=pattern["topic_terms"],
                    industry=record.name)
                if not assessment["eligible"]:
                    raise ReviewError("Industry evidence does not support the pattern: " + str(assessment["rejection_reason"]))
        return
    raise ReviewError("Unknown review entity", 404)


def apply_review(db: Session, kind: str, record, decision: ReviewDecision, actor: str) -> None:
    """Commit status, legacy knowledge history and canonical audit event together."""
    if kind not in REVIEW_MODELS or not isinstance(record, REVIEW_MODELS[kind]):
        raise ReviewError("Unknown review entity", 404)
    if not _text(actor):
        raise ReviewError("Reviewer identity is required")
    previous = record.review_status
    if decision.status not in TRANSITIONS.get(previous, set()):
        raise ReviewError(f"Cannot transition {kind} from {previous} to {decision.status}", 409)
    if len(decision.note.strip()) < 8:
        raise ReviewError("A meaningful rationale is required")
    if decision.status == "approved":
        if not all(getattr(decision, key) for key in CONFIRMATIONS):
            raise ReviewError("Approval requires source inspection, claim support, classification and limitations confirmations")
        validate_evidence(db, kind, record)
    if kind == "design" and previous == "approved" and decision.status == "archived":
        from app.visual_intelligence.contracts import Domain
        if record.domain in {d.value for d in Domain}:
            from app.visual_intelligence.catalogue import ensure_no_dependents
            try:
                ensure_no_dependents(db, record.id)
            except ValueError as error:
                raise ReviewError(str(error), 409) from error
        from app.typography_catalogue import DOMAIN_KINDS, TypographyError, ensure_no_approved_dependents
        if record.domain in DOMAIN_KINDS:
            try:
                ensure_no_approved_dependents(db, record)
            except TypographyError as error:
                raise ReviewError(str(error), 409) from error
    try:
        record.review_status = decision.status
        if kind == "knowledge":
            db.add(ReviewHistory(knowledge_item_id=record.id, previous_status=previous,
                                 new_status=decision.status, actor=actor, note=decision.note))
            if decision.status != "approved":
                record.chunks.clear()
        db.add(AuditLog(actor=actor, action=ENTITY_NAMES[kind] + ".reviewed",
                        entity_type=ENTITY_NAMES[kind], entity_id=record.id,
                        details={"previous_status": previous, "new_status": decision.status,
                                 "note": decision.note,
                                 "confirmations": decision.model_dump(exclude={"status", "note"})}))
        db.commit()
    except Exception:
        db.rollback()
        raise
