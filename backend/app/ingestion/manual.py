"""Deterministic ingestion of administrator-supplied text; no network or AI calls."""

from hashlib import sha256

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AuditLog, IngestionJob, KnowledgeItem, Source, SourceVersion
from app.schemas import ManualIngestionCreate


def clean_text(value: str) -> str:
    """Normalize line endings and trailing whitespace while preserving paragraphs."""
    return "\n".join(line.rstrip() for line in value.replace("\r\n", "\n").replace("\r", "\n").splitlines()).strip()


def ingest_manual_text(
    payload: ManualIngestionCreate,
    db: Session,
    actor: str,
    idempotency_key: str | None = None,
) -> IngestionJob:
    cleaned_text = clean_text(payload.extracted_text)
    if not cleaned_text:
        raise ValueError("Extracted text cannot be blank")

    request_fingerprint = sha256(
        "\x1f".join(
            [payload.source_id, payload.title.strip(), payload.category.strip(), payload.summary.strip(), cleaned_text,
             payload.evidence_classification or "", payload.source_locator or ""]
        ).encode("utf-8")
    ).hexdigest()

    if idempotency_key:
        previous = db.scalar(select(IngestionJob).where(IngestionJob.idempotency_key == idempotency_key))
        if previous is not None:
            if previous.result_data.get("request_fingerprint") != request_fingerprint:
                raise ValueError("Idempotency-Key was already used for a different request")
            return previous

    source = db.get(Source, payload.source_id)
    if source is None:
        raise LookupError("Source not found")

    content_hash = sha256(cleaned_text.encode("utf-8")).hexdigest()
    source_version = db.scalar(
        select(SourceVersion).where(
            SourceVersion.source_id == source.id,
            SourceVersion.content_hash == content_hash,
        )
    )

    result: dict = {
        "request_fingerprint": request_fingerprint,
        "content_hash": content_hash,
        "review_status": "pending_review",
    }
    outcome = "pending_review"
    if source_version is not None:
        outcome = "duplicate_source_content"
        result.update({"outcome": outcome, "existing_source_version_id": source_version.id})
    else:
        version = SourceVersion(
            source_id=source.id,
            original_url=source.url,
            content_type="text/plain",
            extraction_method="admin_supplied_text",
            content_hash=content_hash,
            extracted_text=cleaned_text,
        )
        db.add(version)
        db.flush()
        normalized_title = " ".join(payload.title.casefold().split())
        existing_item = db.scalar(
            select(KnowledgeItem).where(KnowledgeItem.normalized_title == normalized_title)
        )
        if existing_item is not None:
            outcome = "possible_conflict"
            result.update(
                {
                    "outcome": outcome,
                    "possible_conflict_knowledge_item_id": existing_item.id,
                    "source_version_id": version.id,
                    "review_status": "pending_review",
                }
            )
        else:
            item = KnowledgeItem(
                title=payload.title.strip(),
                normalized_title=normalized_title,
                knowledge_type="manually_ingested_draft",
                category=payload.category.strip(),
                summary=payload.summary.strip(),
                details=None,
                evidence_classification=payload.evidence_classification,
                source_locator=payload.source_locator,
                review_status="pending_review",
                source_id=source.id,
            )
            db.add(item)
            db.flush()
            result.update(
                {
                    "outcome": outcome,
                    "source_version_id": version.id,
                    "knowledge_item_id": item.id,
                }
            )
            db.add(
                AuditLog(
                    actor=actor,
                    action="knowledge.created_from_manual_ingestion",
                    entity_type="knowledge_item",
                    entity_id=item.id,
                    details={"job_type": "manual_text", "review_status": "pending_review"},
                )
            )

    job = IngestionJob(
        source_id=source.id,
        job_type="manual_text",
        status="completed",
        idempotency_key=idempotency_key,
        result_data=result,
        created_by=actor,
    )
    db.add(job)
    db.flush()
    db.add(
        AuditLog(
            actor=actor,
            action="ingestion.manual_text.completed",
            entity_type="ingestion_job",
            entity_id=job.id,
            details={"outcome": outcome, "source_id": source.id},
        )
    )
    db.commit()
    db.refresh(job)
    return job
