import re
from urllib.parse import urlsplit

from sqlalchemy.orm import Session

from app.creative_engine.industry_intelligence import business_model_kind, classify_industry
from app.knowledge_taxonomy import EVIDENCE_CLASSIFICATIONS
from app.models import Source
from app.retrieval.service import search_knowledge


_RELEVANCE_STOP_WORDS = {"about", "after", "also", "and", "are", "audience", "brand", "for", "from", "into", "its", "that", "the", "their", "this", "with"}
_CATEGORY_TERMS = {
    "visual": {"visual", "identity", "branding", "design system", "brand strategy"},
    "color": {"color", "colour", "palette", "contrast", "accessibility"},
    "typography": {"typography", "type", "readability", "font"},
    "layout": {"layout", "navigation", "information architecture", "composition"},
    "imagery": {"imagery", "photography", "illustration", "image"},
    "ux": {"ux", "user experience", "usability", "conversion", "navigation"},
    "motion": {"motion", "animation", "interaction", "transition"},
    "technical": {"technical", "performance", "responsive", "implementation"},
    "accessibility": {"accessibility", "keyboard", "screen reader", "wcag"},
}


def _tokens(text: str | None) -> set[str]:
    return {token for token in re.findall(r"[a-z0-9]+", (text or "").casefold()) if len(token) > 3 and token not in _RELEVANCE_STOP_WORDS}


def _is_traceable_http_url(value: str | None) -> bool:
    try:
        parsed = urlsplit(value or "")
        return parsed.scheme in {"http", "https"} and bool(parsed.hostname)
    except ValueError:
        return False


def assess_evidence_relevance(
    item: dict,
    *,
    decision_category: str,
    topic_terms: str,
    industry: str | None = None,
    audience: str | None = None,
    business_model: str | None = None,
) -> dict:
    """Explain a deterministic evidence gate; scores are ordering aids, never confidence."""
    result = {"eligible": False, "score": 0, "relationship": "weak_or_insufficient_match", "reason": "", "rejection_reason": None}
    if item.get("review_status") != "approved":
        result["rejection_reason"] = "review_status_not_approved"
        result["reason"] = "Only approved knowledge can support a creative decision."
        return result
    classification = item.get("evidence_classification")
    if classification not in EVIDENCE_CLASSIFICATIONS:
        result["rejection_reason"] = "evidence_classification_invalid"
        result["reason"] = "Missing or invalid evidence classification cannot support a creative decision."
        return result
    if classification == "hypothesis":
        result["rejection_reason"] = "hypothesis_not_factual_evidence"
        result["reason"] = "A hypothesis may be considered as an idea, but cannot be presented as established evidence."
        return result
    source = item.get("source")
    if not isinstance(source, dict) or not _is_traceable_http_url(source.get("url")):
        result["rejection_reason"] = "traceable_source_missing"
        result["reason"] = "Evidence needs a linked source with a traceable URL."
        return result
    if not str(item.get("source_locator") or "").strip():
        result["rejection_reason"] = "source_locator_missing"
        result["reason"] = "Evidence needs an item-level source locator."
        return result
    category = str(item.get("category") or "").casefold().replace("_", " ").replace("-", " ")
    category_terms = _CATEGORY_TERMS.get(decision_category, {decision_category})
    category_match = any(re.search(rf"\b{re.escape(term)}\b", category) for term in category_terms)
    if not category_match:
        result["rejection_reason"] = "decision_knowledge_category_mismatch"
        result["reason"] = f"Knowledge category '{item.get('category')}' does not match decision category '{decision_category}'."
        return result
    content = f"{item.get('title', '')} {item.get('summary', '')} {item.get('details') or ''}"
    topic_tokens = _tokens(topic_terms)
    overlap = topic_tokens & _tokens(content)
    required_overlap = min(2, len(topic_tokens))
    if len(overlap) < required_overlap:
        result["rejection_reason"] = "insufficient_topical_overlap"
        result["reason"] = "Category matched, but item content does not contain enough decision-topic support."
        return result

    facets = item.get("facets") or {}
    matched_axes = []
    for facet_type, requested in (("industry", industry), ("audience", audience), ("business_model", business_model)):
        available = {" ".join(value.casefold().split()) for value in facets.get(facet_type, []) if isinstance(value, str)}
        normalized = " ".join((requested or "").casefold().split())
        if not normalized or not available:
            continue
        matched = normalized in available
        if facet_type == "industry" and normalized:
            requested_category, _ = classify_industry(normalized)
            available_categories = {classify_industry(value)[0] for value in available}
            matched = matched or (requested_category is not None and requested_category in available_categories)
        if facet_type == "business_model" and normalized:
            requested_model = business_model_kind(normalized)
            available_models = {business_model_kind(value) for value in available}
            matched = matched or (requested_model is not None and requested_model in available_models)
        if facet_type != "industry" and not matched:
            matched = any(re.search(rf"\b{re.escape(value)}\b", normalized) for value in available)
        if not matched:
            result["rejection_reason"] = f"{facet_type}_facet_mismatch"
            result["reason"] = f"The available {facet_type} facets do not match the supplied brand context."
            return result
        matched_axes.append(facet_type)

    source_metadata = 0 if not source else sum(bool(source.get(key)) for key in ("url", "license", "repository_revision", "last_verified_date"))
    score = 4 + min(len(overlap), 3) + len(matched_axes) * 2 + source_metadata
    if "industry" in matched_axes:
        relationship = "directly_relevant_design_guidance"
    elif matched_axes:
        relationship = "contextual_support"
    else:
        relationship = "general_design_knowledge"
    warnings = []
    if source_metadata < 4:
        warnings.append("Source provenance metadata is incomplete.")
    warnings.append("Approval and metadata completeness do not establish source authority or claim-level truth.")
    reasons = [f"Decision and knowledge categories match ({decision_category}/{item.get('category')}).", f"Topical overlap: {', '.join(sorted(overlap))}."]
    if matched_axes:
        reasons.append(f"Context facets match: {', '.join(matched_axes)}.")
    else:
        reasons.append("No matching audience/business-model/industry facets were available; treated as general design knowledge.")
    result.update(eligible=True, score=score, relationship=relationship, reason=" ".join(reasons), limitations=warnings)
    return result


def rank_relevant_evidence(
    items: list[dict],
    *,
    decision_category: str,
    topic_terms: str,
    industry: str | None = None,
    audience: str | None = None,
    business_model: str | None = None,
    limit: int = 2,
) -> tuple[list[dict], list[dict]]:
    assessed = []
    rejected = []
    for item in items:
        assessment = assess_evidence_relevance(item, decision_category=decision_category, topic_terms=topic_terms,
                                               industry=industry, audience=audience, business_model=business_model)
        record = {**item, "relevance": assessment}
        if assessment["eligible"]:
            assessed.append(record)
        else:
            rejected.append({"evidence_id": item.get("knowledge_item_id"), "reason": assessment["rejection_reason"]})
    assessed.sort(key=lambda row: (-row["relevance"]["score"], -float(row.get("rank_score") or 0), row.get("knowledge_item_id") or ""))
    return assessed[:limit], rejected


def retrieve_evidence(db: Session, queries: list[str], *, limit_per_query: int = 4, category: str | None = None) -> dict:
    """Return deduplicated, approved knowledge hits with item-level provenance."""
    if not 1 <= limit_per_query <= 10:
        raise ValueError("limit_per_query must be between 1 and 10")

    collected: dict[str, dict] = {}
    modes: list[str] = []
    for query in dict.fromkeys(query.strip() for query in queries if query.strip()):
        hits, mode = search_knowledge(db, query, category=category, limit=limit_per_query, evidence_only=True)
        modes.append(mode)
        for hit in hits:
            item = hit["item"]
            if item.review_status != "approved":
                continue
            if not item.evidence_classification or item.evidence_classification == "hypothesis":
                continue
            if not (item.source_locator or "").strip():
                continue
            if item.id not in collected:
                source = db.get(Source, item.source_id) if item.source_id else None
                if source is None or not _is_traceable_http_url(source.url):
                    continue
                collected[item.id] = {
                    "knowledge_item_id": item.id,
                    "title": item.title,
                    "knowledge_type": item.knowledge_type,
                    "evidence_classification": item.evidence_classification,
                    "source_locator": item.source_locator,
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
                        "research_metadata": source.research_metadata or {},
                    },
                    "retrieval_mode": mode,
                    "rank_score": hit["score"],
                    "query": query,
                    "facets": {},
                }
                for facet in item.facets:
                    collected[item.id]["facets"].setdefault(facet.facet_type, []).append(facet.value)
    ordered = sorted(collected.values(), key=lambda item: (-float(item["rank_score"] or 0), item["knowledge_item_id"]))
    return {"items": ordered, "retrieval_modes": sorted(set(modes))}
