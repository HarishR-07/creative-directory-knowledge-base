"""Approved-only embedding generation and hybrid retrieval."""

from datetime import datetime, timezone
from hashlib import sha256
import math
import re

from sqlalchemy import case, exists, func, or_, select
from sqlalchemy.orm import Session

from app.models import AuditLog, KnowledgeChunk, KnowledgeEmbedding, KnowledgeFacet, KnowledgeItem, Source
from app.knowledge_taxonomy import TRUSTED_EVIDENCE_CLASSIFICATIONS
from app.retrieval.providers import EmbeddingProvider
from app.retrieval.types import validate_vector

CHUNK_SIZE = 1200
CHUNK_OVERLAP = 160


def split_knowledge(item: KnowledgeItem) -> list[str]:
    text = "\n\n".join(part.strip() for part in [item.title, item.summary, item.details or ""] if part.strip())
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + CHUNK_SIZE, len(text))
        if end < len(text):
            boundary = max(text.rfind("\n", start + CHUNK_SIZE // 2, end), text.rfind(". ", start + CHUNK_SIZE // 2, end))
            if boundary > start:
                end = boundary + 1
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(text):
            break
        start = max(end - CHUNK_OVERLAP, start + 1)
    return chunks


def _chunk_hash(text: str) -> str:
    return sha256(text.encode("utf-8")).hexdigest()


def generate_item_embeddings(db: Session, item_id: str, provider: EmbeddingProvider, actor: str = "system") -> dict:
    item = db.get(KnowledgeItem, item_id)
    if item is None:
        raise LookupError("Knowledge item not found")
    if item.review_status != "approved":
        raise PermissionError("Only approved knowledge can be embedded")

    chunks = split_knowledge(item)
    if not chunks:
        raise ValueError("Knowledge item has no text to embed")
    hashes = [_chunk_hash(chunk) for chunk in chunks]
    existing = list(
        db.scalars(
            select(KnowledgeChunk)
            .where(KnowledgeChunk.knowledge_item_id == item.id)
            .order_by(KnowledgeChunk.chunk_index)
        )
    )
    if [chunk.content_hash for chunk in existing] == hashes and all(
        any(embedding.provider_name == provider.name and embedding.model_name == provider.model for embedding in chunk.embeddings)
        for chunk in existing
    ):
        return {"knowledge_item_id": item.id, "chunks": len(existing), "provider": provider.name, "model": provider.model, "already_current": True}

    vectors = provider.embed(chunks)
    if len(vectors) != len(chunks):
        raise ValueError("Embedding provider returned a different number of vectors than input chunks")
    validated = [validate_vector(vector) for vector in vectors]
    dimensions = len(validated[0])
    if any(len(vector) != dimensions for vector in validated):
        raise ValueError("Embedding provider returned inconsistent vector dimensions")

    item.chunks.clear()
    db.flush()
    new_chunks = [
        KnowledgeChunk(knowledge_item_id=item.id, chunk_index=index, content=chunk, content_hash=hashes[index])
        for index, chunk in enumerate(chunks)
    ]
    db.add_all(new_chunks)
    db.flush()
    db.add_all(
        [
            KnowledgeEmbedding(
                knowledge_chunk_id=chunk.id,
                provider_name=provider.name,
                model_name=provider.model,
                dimensions=dimensions,
                vector_data=vector,
            )
            for chunk, vector in zip(new_chunks, validated, strict=True)
        ]
    )
    db.add(
        AuditLog(
            actor=actor,
            action="knowledge.embedded",
            entity_type="knowledge_item",
            entity_id=item.id,
            details={"provider": provider.name, "model": provider.model, "chunks": len(chunks)},
        )
    )
    db.commit()
    return {"knowledge_item_id": item.id, "chunks": len(chunks), "provider": provider.name, "model": provider.model, "dimensions": dimensions, "already_current": False}


def cosine_similarity(left: list[float], right: list[float]) -> float:
    if len(left) != len(right):
        raise ValueError("Embedding dimensions do not match")
    dot = sum(a * b for a, b in zip(left, right, strict=True))
    norm_left = math.sqrt(sum(a * a for a in left))
    norm_right = math.sqrt(sum(b * b for b in right))
    if norm_left == 0 or norm_right == 0:
        raise ValueError("Cosine similarity is undefined for a zero vector")
    return dot / (norm_left * norm_right)


def _filtered_items(category: str | None, industry: str | None, technology: str | None, evidence_only: bool = False):
    statement = select(KnowledgeItem).where(KnowledgeItem.review_status == "approved")
    if evidence_only:
        statement = statement.where(
            KnowledgeItem.evidence_classification.in_(TRUSTED_EVIDENCE_CLASSIFICATIONS),
            KnowledgeItem.source_id.is_not(None),
            exists(select(Source.id).where(Source.id == KnowledgeItem.source_id, Source.url.is_not(None), func.trim(Source.url) != "")),
        )
    if category:
        statement = statement.where(KnowledgeItem.category == category)
    for kind, value in (("industry", industry), ("technology", technology)):
        if value:
            normalized = " ".join(value.casefold().split())
            statement = statement.where(
                exists(
                    select(KnowledgeFacet.id).where(
                        KnowledgeFacet.knowledge_item_id == KnowledgeItem.id,
                        KnowledgeFacet.facet_type == kind,
                        KnowledgeFacet.normalized_value == normalized,
                    )
                )
            )
    return statement


def search_knowledge(
    db: Session,
    query: str,
    *,
    category: str | None = None,
    industry: str | None = None,
    technology: str | None = None,
    provider: EmbeddingProvider | None = None,
    limit: int = 20,
    evidence_only: bool = False,
) -> tuple[list[dict], str]:
    terms = list(dict.fromkeys(re.findall(r"[\w-]+", query.casefold())))
    if not terms:
        return [], "keyword"

    statement = _filtered_items(category, industry, technology, evidence_only)
    keyword_conditions = []
    term_scores = []
    for term in terms:
        escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped}%"
        matches = [KnowledgeItem.title.ilike(pattern, escape="\\"), KnowledgeItem.summary.ilike(pattern, escape="\\"), KnowledgeItem.details.ilike(pattern, escape="\\")]
        keyword_conditions.extend(matches)
        term_scores.append(case((or_(*matches), 1), else_=0))
    keyword_statement = (statement.where(or_(*keyword_conditions))
                         .order_by(sum(term_scores).desc(), KnowledgeItem.id)
                         .limit(max(limit * 4, 40)))
    keyword_items = list(db.scalars(keyword_statement))
    keyword_rank: dict[str, int] = {}
    for rank, item in enumerate(keyword_items, start=1):
        keyword_rank[item.id] = rank

    vector_rank: dict[str, int] = {}
    if provider is not None:
        query_vectors = provider.embed([query])
        if len(query_vectors) != 1:
            raise ValueError("Embedding provider must return exactly one query vector")
        query_vector = validate_vector(query_vectors[0])
        base = _filtered_items(category, industry, technology, evidence_only)
        if db.bind is not None and db.bind.dialect.name == "postgresql":
            distance = KnowledgeEmbedding.vector_data.cosine_distance(query_vector)
            ranked = db.execute(
                select(KnowledgeItem.id, distance.label("distance"))
                .join(KnowledgeChunk, KnowledgeChunk.knowledge_item_id == KnowledgeItem.id)
                .join(KnowledgeEmbedding, KnowledgeEmbedding.knowledge_chunk_id == KnowledgeChunk.id)
                .where(
                    KnowledgeItem.id.in_(base.with_only_columns(KnowledgeItem.id)),
                    KnowledgeEmbedding.provider_name == provider.name,
                    KnowledgeEmbedding.model_name == provider.model,
                    KnowledgeEmbedding.dimensions == len(query_vector),
                )
                .order_by(distance)
                .limit(max(limit * 4, 40))
            ).all()
            seen: set[str] = set()
            for item_id, _distance in ranked:
                if item_id not in seen:
                    vector_rank[item_id] = len(vector_rank) + 1
                    seen.add(item_id)
        else:
            ranked = db.execute(
                select(KnowledgeItem.id, KnowledgeEmbedding.vector_data)
                .join(KnowledgeChunk, KnowledgeChunk.knowledge_item_id == KnowledgeItem.id)
                .join(KnowledgeEmbedding, KnowledgeEmbedding.knowledge_chunk_id == KnowledgeChunk.id)
                .where(
                    KnowledgeItem.id.in_(base.with_only_columns(KnowledgeItem.id)),
                    KnowledgeEmbedding.provider_name == provider.name,
                    KnowledgeEmbedding.model_name == provider.model,
                    KnowledgeEmbedding.dimensions == len(query_vector),
                )
            ).all()
            best: dict[str, float] = {}
            for item_id, vector in ranked:
                best[item_id] = max(best.get(item_id, -1.0), cosine_similarity(query_vector, vector))
            for rank, item_id in enumerate(sorted(best, key=best.get, reverse=True), start=1):
                vector_rank[item_id] = rank

    all_ids = set(keyword_rank) | set(vector_rank)
    if not all_ids:
        return [], "keyword"
    merged_rank = {
        item_id: (1 / (60 + keyword_rank[item_id]) if item_id in keyword_rank else 0)
        + (1 / (60 + vector_rank[item_id]) if item_id in vector_rank else 0)
        for item_id in all_ids
    }
    ordered_ids = sorted(all_ids, key=lambda item_id: (-merged_rank[item_id], item_id))[:limit]
    items = {item.id: item for item in db.scalars(select(KnowledgeItem).where(KnowledgeItem.id.in_(ordered_ids)))}
    results = [
        {
            "item": items[item_id],
            "score": round(merged_rank[item_id], 6),
            "match_type": "hybrid" if item_id in keyword_rank and item_id in vector_rank else "keyword" if item_id in keyword_rank else "semantic",
        }
        for item_id in ordered_ids
        if item_id in items
    ]
    mode = "hybrid" if keyword_rank and vector_rank else "semantic" if vector_rank else "keyword"
    return results, mode
