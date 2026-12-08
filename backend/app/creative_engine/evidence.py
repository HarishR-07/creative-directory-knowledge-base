from sqlalchemy.orm import Session

from app.models import Source
from app.retrieval.service import search_knowledge


def retrieve_evidence(db: Session, queries: list[str], *, limit_per_query: int = 4, category: str | None = None) -> dict:
    """Return deduplicated, approved knowledge hits with item-level provenance."""
    if not 1 <= limit_per_query <= 10:
        raise ValueError("limit_per_query must be between 1 and 10")

    collected: dict[str, dict] = {}
    modes: list[str] = []
    for query in dict.fromkeys(query.strip() for query in queries if query.strip()):
        hits, mode = search_knowledge(db, query, category=category, limit=limit_per_query)
        modes.append(mode)
        for hit in hits:
            item = hit["item"]
            if item.review_status != "approved":
                continue
            if item.id not in collected:
                source = db.get(Source, item.source_id) if item.source_id else None
                collected[item.id] = {
                    "knowledge_item_id": item.id,
                    "title": item.title,
                    "knowledge_type": item.knowledge_type,
                    "category": item.category,
                    "summary": item.summary,
                    "details": item.details,
                    "review_status": item.review_status,
                    "source": None if source is None else {
                        "source_id": source.id,
                        "name": source.name,
                        "url": source.url,
                        "license": source.license,
                        "repository_revision": source.repository_revision,
                        "last_verified_date": source.last_verified_date.isoformat() if source.last_verified_date else None,
                    },
                    "retrieval_mode": mode,
                    "rank_score": hit["score"],
                    "query": query,
                }
    return {"items": list(collected.values()), "retrieval_modes": sorted(set(modes))}
