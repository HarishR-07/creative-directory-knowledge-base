"""Read-only knowledge inventory, quality triage, and coverage reporting."""

from collections import Counter, defaultdict
from datetime import date, timedelta
from itertools import combinations
import re
from urllib.parse import urlsplit

from sqlalchemy import func, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.models import (
    AuditLog, ColorPalette, ColorSwatch, DesignExample, DesignIntelligenceRecord,
    DesignObservation, IndustryProfile, IngestionJob, KnowledgeChunk, KnowledgeEmbedding,
    KnowledgeFacet, KnowledgeItem, ReviewHistory, Source, SourceVersion, Technology,
)


ENTITY_MODELS = {
    "knowledge_items": KnowledgeItem, "sources": Source, "source_versions": SourceVersion,
    "review_history": ReviewHistory, "ingestion_jobs": IngestionJob, "audit_logs": AuditLog,
    "knowledge_facets": KnowledgeFacet, "knowledge_chunks": KnowledgeChunk,
    "embeddings": KnowledgeEmbedding, "technologies": Technology,
    "industry_profiles": IndustryProfile, "design_intelligence_records": DesignIntelligenceRecord,
    "color_palettes": ColorPalette, "color_swatches": ColorSwatch,
    "design_examples": DesignExample, "design_observations": DesignObservation,
}

REVIEWABLE_MODELS = {
    "knowledge_items": KnowledgeItem,
    "technologies": Technology,
    "industry_profiles": IndustryProfile,
    "design_intelligence_records": DesignIntelligenceRecord,
    "color_palettes": ColorPalette,
    "design_examples": DesignExample,
}

TOPIC_TERMS = {
    "brand positioning": ("positioning", "brand strategy", "differentiation"),
    "visual identity": ("visual identity", "brand identity", "visual system"),
    "colour systems": ("color", "colour", "palette", "contrast"),
    "typography": ("typography", "type", "readability"),
    "layout": ("layout", "composition", "information architecture"),
    "navigation": ("navigation", "menu", "wayfinding"),
    "UX patterns": ("ux", "user experience", "usability", "interaction"),
    "conversion and journeys": ("conversion", "journey", "call to action", "form"),
    "accessibility": ("accessibility", "keyboard", "screen reader", "wcag"),
    "responsive design": ("responsive", "mobile", "breakpoint"),
    "performance": ("performance", "loading", "optimization", "caching"),
    "imagery": ("imagery", "photography", "illustration", "image"),
    "motion and interaction": ("motion", "animation", "transition", "interaction"),
    "technical implementation": ("technical", "implementation", "frontend", "architecture"),
}

KNOWN_STATUSES = ("draft", "pending_review", "approved", "rejected", "research_required", "archived")
MIN_USEFUL_SUMMARY_CHARS = 80
MIN_INDUSTRY_ITEMS = 3
MIN_INDUSTRY_SOURCES = 2


def _tokens(text: str | None) -> set[str]:
    return {token for token in re.findall(r"[a-z0-9]+", (text or "").casefold()) if len(token) > 2}


def _safe_source(source: Source | None) -> dict | None:
    if source is None:
        return None
    origin = None
    if source.url:
        try:
            parsed = urlsplit(source.url)
            origin = f"{parsed.scheme}://{parsed.hostname}" if parsed.scheme and parsed.hostname else None
        except ValueError:
            origin = None
    return {"source_id": source.id, "origin": origin, "source_type": source.source_type,
            "license": source.license, "repository_revision": source.repository_revision,
            "last_verified_date": source.last_verified_date.isoformat() if source.last_verified_date else None}


def _counts(values) -> dict[str, int]:
    counts = Counter(value for value in values if value)
    return dict(sorted(counts.items()))


AUDIT_DETAIL_MODELS = {
    "knowledge_items": KnowledgeItem, "sources": Source, "knowledge_facets": KnowledgeFacet,
    "technologies": Technology, "industry_profiles": IndustryProfile,
    "design_intelligence_records": DesignIntelligenceRecord, "color_palettes": ColorPalette,
    "design_examples": DesignExample,
}


def _load_records(db: Session) -> tuple[dict[str, int], dict[str, list]]:
    counts = {name: int(db.scalar(select(func.count()).select_from(model)) or 0) for name, model in ENTITY_MODELS.items()}
    records = {name: list(db.scalars(select(model))) for name, model in AUDIT_DETAIL_MODELS.items()}
    return counts, records


def build_knowledge_audit(db: Session, *, as_of: date | None = None) -> dict:
    """Return a deterministic report. This function only issues SELECT queries."""
    as_of = as_of or date.today()
    try:
        dialect = db.get_bind().dialect.name
        if dialect == "sqlite":
            db.connection().exec_driver_sql("PRAGMA query_only = ON")
        elif dialect == "postgresql":
            db.connection().exec_driver_sql("SET TRANSACTION READ ONLY")
        else:
            return {
                "report_version": "knowledge_quality_audit.v1",
                "database": {"status": "unavailable", "reason": "The configured database dialect has no read-only audit mode.", "read_only": True},
                "inventory": None, "provenance": None, "review": None, "coverage": None, "retrieval_readiness": None,
                "limitations": ["No inventory counts were produced because a safe read-only transaction could not be established."],
            }
        entity_counts, records = _load_records(db)
    except OperationalError:
        return {
            "report_version": "knowledge_quality_audit.v1",
            "database": {"status": "unavailable", "reason": "Required application tables are missing or the database is unreachable.", "read_only": True},
            "inventory": None, "provenance": None, "review": None, "coverage": None, "retrieval_readiness": None,
            "limitations": ["No inventory counts were produced because the configured database schema could not be queried."],
        }

    knowledge = records["knowledge_items"]
    sources = {source.id: source for source in records["sources"]}
    facets_by_item: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    for facet in records["knowledge_facets"]:
        facets_by_item[facet.knowledge_item_id][facet.facet_type].add(facet.value)

    status_counts = {status: 0 for status in KNOWN_STATUSES}
    status_counts.update(_counts(item.review_status for item in knowledge))
    by_category = _counts(item.category for item in knowledge)
    by_industry = Counter()
    for item_id, facets in facets_by_item.items():
        for industry in facets.get("industry", set()):
            by_industry[industry] += 1

    source_usage = Counter(item.source_id for item in knowledge if item.source_id)
    records_by_source = [
        {"source_id": source_id, "knowledge_item_count": count}
        for source_id, count in sorted(source_usage.items(), key=lambda pair: pair[0])
    ]
    unlinked = [item for item in knowledge if not item.source_id or item.source_id not in sources]
    catalogue_source_usage = Counter()
    catalogue_unlinked = Counter()
    for entity_name in ("technologies", "design_intelligence_records", "design_examples"):
        for row in records[entity_name]:
            if row.source_id:
                catalogue_source_usage[row.source_id] += 1
            else:
                catalogue_unlinked[entity_name] += 1
    all_source_usage = source_usage + catalogue_source_usage
    source_record_counts = [
        {"source_id": source_id, "record_count": count,
         "knowledge_item_count": source_usage.get(source_id, 0),
         "catalogue_record_count": catalogue_source_usage.get(source_id, 0)}
        for source_id, count in sorted(all_source_usage.items())
    ]

    missing_source_metadata = Counter()
    source_inspection_status = Counter()
    stale_sources = []
    stale_before = as_of - timedelta(days=730)
    for source in sources.values():
        for field, value in (("url", source.url), ("license", source.license), ("repository_revision", source.repository_revision), ("last_verified_date", source.last_verified_date)):
            if value is None or (isinstance(value, str) and not value.strip()):
                missing_source_metadata[field] += 1
        research_metadata = source.research_metadata or {}
        verification_status = str(research_metadata.get("verification_status") or "unrecorded")
        if "inaccessible" in verification_status or "could_not_verify" in verification_status:
            source_inspection_status["inaccessible_or_unverified"] += 1
        elif verification_status == "unrecorded":
            source_inspection_status["unrecorded"] += 1
        else:
            source_inspection_status["inspected_status_recorded"] += 1
        for field in ("publisher", "publication_date", "accessed_date", "verification_status"):
            if not research_metadata.get(field):
                missing_source_metadata[f"research_metadata.{field}"] += 1
        if not (research_metadata.get("author") or research_metadata.get("authors")):
            missing_source_metadata["research_metadata.author_or_authors"] += 1
        if source.last_verified_date and source.last_verified_date < stale_before:
            stale_sources.append({"source_id": source.id, "last_verified_date": source.last_verified_date.isoformat(), "age_days": (as_of - source.last_verified_date).days})
    stale_sources.sort(key=lambda row: row["source_id"])

    title_groups: dict[str, list] = defaultdict(list)
    summary_groups: dict[tuple[str, str], list] = defaultdict(list)
    for item in knowledge:
        normalized_title = " ".join(sorted(_tokens(item.title)))
        if normalized_title:
            title_groups[normalized_title].append(item)
        normalized_summary = " ".join(sorted(_tokens(item.summary)))
        if normalized_summary:
            summary_groups[(item.category.casefold(), normalized_summary)].append(item)

    duplicate_candidates = []
    for key, group in title_groups.items():
        if len(group) > 1:
            duplicate_candidates.append({"kind": "title_variant", "normalized_key": key, "knowledge_item_ids": sorted(item.id for item in group), "finding": "Titles normalize to the same words; inspect for duplicated or conflicting variants."})
    for (category, _), group in summary_groups.items():
        if len(group) > 1:
            duplicate_candidates.append({"kind": "same_summary", "category": category, "knowledge_item_ids": sorted(item.id for item in group), "finding": "Same category and normalized summary; inspect for duplicate or conflicting records."})
    duplicate_candidates.sort(key=lambda row: (row["kind"], row["knowledge_item_ids"]))

    contradiction_candidates = []
    opposing_terms = (("always", "never"), ("include", "exclude"), ("increase", "decrease"),
                      ("required", "optional"), ("show", "hide"), ("use", "avoid"),
                      ("must", "must not"), ("supports", "does not support"))
    for left, right in combinations(knowledge, 2):
        if left.category.casefold() != right.category.casefold():
            continue
        left_title, right_title = _tokens(left.title), _tokens(right.title)
        union = left_title | right_title
        overlap = len(left_title & right_title) / len(union) if union else 0
        if overlap < 0.5:
            continue
        left_text = f"{left.summary} {left.details or ''}".casefold()
        right_text = f"{right.summary} {right.details or ''}".casefold()
        conflicts = [pair for pair in opposing_terms if (pair[0] in left_text and pair[1] in right_text) or (pair[1] in left_text and pair[0] in right_text)]
        if conflicts:
            contradiction_candidates.append({"kind": "possible_contradiction", "knowledge_item_ids": sorted((left.id, right.id)),
                "conflicting_language": [list(pair) for pair in conflicts],
                "finding": "Similar category/title and opposing language need human comparison; no contradiction is asserted."})

    quality_by_item: dict[str, list[str]] = {}
    critical_findings = []
    recommended_findings = []
    informational_findings = []
    for item in knowledge:
        issues = []
        if not item.source_id or item.source_id not in sources:
            issues.append("No traceable source attribution")
        elif sources[item.source_id].last_verified_date and sources[item.source_id].last_verified_date < stale_before:
            issues.append("Source verification date is more than two years old")
        summary = (item.summary or "").strip()
        if not summary:
            issues.append("Summary is empty")
        elif len(summary) < MIN_USEFUL_SUMMARY_CHARS or len(_tokens(summary)) < 10:
            issues.append("Summary may be too short to support meaningful retrieval")
        if not item.evidence_classification:
            issues.append("Evidence classification is missing")
        elif item.evidence_classification == "hypothesis":
            issues.append("Hypothesis is not factual evidence and is excluded from the creative evidence pack")
        if item.source_id and item.source_id in sources and not item.source_locator:
            issues.append("Source locator is missing; attribution is item-level only")
        if not (item.details or "").strip():
            issues.append("Record scope and limitations are not documented")
        elif not re.search(r"\b(scope|limitation|limitations|applies to|does not|not a universal)\b", item.details, re.IGNORECASE):
            issues.append("Record scope or limitations may be unclear")
        broad_claim_pattern = r"\b(always|never|every|guarantee[sd]?|proves?|will\s+(?:increase|improve|boost)\s+(?:conversion|engagement|sales))\b"
        if re.search(broad_claim_pattern, f"{item.title} {item.summary} {item.details or ''}", re.IGNORECASE):
            issues.append("Absolute or outcome language needs human scope verification")
        if item.source_id in sources:
            source = sources[item.source_id]
            if not source.license:
                issues.append("Source licence metadata is missing")
            if not source.repository_revision:
                issues.append("Source revision metadata is missing")
            if not source.last_verified_date:
                issues.append("Source verification date is missing")
        quality_by_item[item.id] = issues
        critical = [issue for issue in issues if issue in {"No traceable source attribution", "Summary is empty", "Evidence classification is missing"}]
        recommended = [issue for issue in issues if issue not in critical]
        if item.review_status == "approved" and critical:
            critical_findings.append({"record_id": item.id, "title": item.title, "issues": critical})
        if recommended:
            recommended_findings.append({"record_id": item.id, "title": item.title, "issues": recommended})
        if item.review_status != "approved":
            informational_findings.append({"record_id": item.id, "title": item.title, "observation": f"Current review status is {item.review_status}; the human workflow remains authoritative."})

    for field, missing_fields in missing_source_metadata.items():
        # Source IDs are intentionally not expanded here; counts remain the safe summary.
        recommended_findings.append({"record_type": "source", "missing_field": field, "count": missing_fields})
    recommended_findings.extend({"record_type": "duplicate_candidate", **candidate} for candidate in duplicate_candidates)
    recommended_findings.extend({"record_type": "possible_conflict_candidate", **candidate} for candidate in contradiction_candidates)
    critical_findings.sort(key=lambda row: row["record_id"])
    recommended_findings.sort(key=lambda row: (row.get("record_id", ""), row.get("record_type", ""), row.get("missing_field", "")))
    informational_findings.sort(key=lambda row: row["record_id"])

    priorities = []
    for item in knowledge:
        issues = quality_by_item[item.id]
        reasons = []
        if item.review_status == "pending_review":
            reasons.append("Awaiting the existing human review workflow")
        elif item.review_status != "approved":
            reasons.append(f"Current status is {item.review_status}; not approved for evidence use")
        reasons.extend(issues)
        if item.review_status == "approved" and any(text in issues for text in ("No traceable source attribution", "Summary is empty", "Evidence classification is missing")):
            priority = "high"
        elif item.review_status in {"pending_review", "pending_research"} and len(issues) >= 2:
            priority = "high"
        elif reasons:
            priority = "medium" if item.review_status in {"pending_review", "pending_research", "approved"} else "low"
        else:
            priority = "low"
        if item.review_status != "approved" or issues:
            source = sources.get(item.source_id)
            priorities.append({
                "record_id": item.id, "title": item.title, "category": item.category,
                "review_status": item.review_status, "source": _safe_source(source),
                "evidence_classification": item.evidence_classification,
                "source_locator": item.source_locator,
                "missing_provenance": [issue for issue in issues if "source" in issue.casefold() or "licence" in issue.casefold() or "revision" in issue.casefold() or "verification" in issue.casefold()],
                "quality_concerns": issues, "priority": priority, "reasons": reasons,
                "automated_correctness_score": None,
            })
    priority_order = {"high": 0, "medium": 1, "low": 2}
    priorities.sort(key=lambda row: (priority_order[row["priority"]], row["review_status"], row["title"].casefold(), row["record_id"]))

    catalogue_priorities = []
    for entity_name in ("technologies", "industry_profiles", "design_intelligence_records", "color_palettes", "design_examples"):
        for record in records[entity_name]:
            title = getattr(record, "name", None) or getattr(record, "title", "Untitled record")
            status = getattr(record, "review_status", "unknown")
            source_id = getattr(record, "source_id", None)
            source = sources.get(source_id)
            concerns = []
            if source:
                missing_fields = [label for label, value in (("URL", source.url), ("licence", source.license),
                                  ("revision", source.repository_revision), ("verification date", source.last_verified_date)) if not value]
                if missing_fields:
                    concerns.append("Linked source is missing " + ", ".join(missing_fields))
                elif source.last_verified_date and source.last_verified_date < stale_before:
                    concerns.append("Linked source verification date is more than two years old")
            if hasattr(record, "source_id") and not source:
                concerns.append("No traceable source attribution")
            elif not hasattr(record, "source_id"):
                concerns.append("This entity type has no direct source reference field")
            if entity_name == "industry_profiles" and not record.profile_data:
                concerns.append("Industry profile has no structured profile content")
            elif entity_name == "design_intelligence_records" and not record.record_data:
                concerns.append("Design-intelligence record has no structured content")
            elif entity_name == "color_palettes" and not record.description:
                concerns.append("Palette has no explanatory description")
            elif entity_name == "design_examples" and not record.observations:
                concerns.append("Design example has no recorded observations")
            elif entity_name == "technologies" and not record.category:
                concerns.append("Technology category is missing")
            if entity_name == "industry_profiles":
                patterns = (record.profile_data or {}).get("decision_patterns", [])
                usable_patterns = [pattern for pattern in patterns if any(
                    (item := next((knowledge_item for knowledge_item in knowledge if knowledge_item.id == evidence_id), None)) is not None
                    and item.review_status == "approved" and bool(item.evidence_classification)
                    and item.evidence_classification != "hypothesis" and item.source_id in sources
                    for evidence_id in pattern.get("evidence_item_ids", [])
                )]
                if patterns and not usable_patterns:
                    concerns.append("Profile patterns have no currently approved, classified, sourced knowledge references")
                elif not patterns:
                    concerns.append("Industry profile has no evidence-linked decision patterns")
            reasons = ([f"Current status is {status}; not approved for evidence use"] if status not in {"approved", "rejected", "archived"} else []) + concerns
            if status in {"pending_review", "pending_research"} and len(concerns) >= 2:
                priority = "high"
            elif concerns or status in {"pending_review", "pending_research"}:
                priority = "medium"
            else:
                priority = "low"
            if status not in {"approved", "rejected", "archived"} or concerns:
                catalogue_priorities.append({
                    "entity_type": entity_name, "record_id": record.id, "title": title,
                    "category": getattr(record, "category", None) or getattr(record, "domain", None) or entity_name,
                    "review_status": status,
                    "source": _safe_source(source),
                    "missing_provenance": [concern for concern in concerns if "source" in concern.casefold()],
                    "quality_concerns": concerns, "priority": priority, "reasons": reasons,
                    "automated_correctness_score": None,
                })
    catalogue_priorities.sort(key=lambda row: (priority_order[row["priority"]], row["entity_type"], row["title"].casefold(), row["record_id"]))

    topic_coverage = {}
    for topic, terms in TOPIC_TERMS.items():
        term_set = _tokens(" ".join(terms))
        matches = [item for item in knowledge if term_set & _tokens(f"{item.category} {item.title} {item.summary}")]
        approved_matches = [item for item in matches if item.review_status == "approved"]
        independent_sources = {item.source_id for item in approved_matches if item.source_id}
        if not matches:
            state = "no_knowledge"
        elif not approved_matches:
            state = "unreviewed_only"
        else:
            state = "approved_knowledge"
        topic_coverage[topic] = {
            "state": state, "total_records": len(matches), "approved_records": len(approved_matches),
            "distinct_approved_sources": len(independent_sources),
            "multiple_independent_sources": len(independent_sources) > 1,
        }

    industry_values = set(by_industry)
    industry_values.update(profile.name for profile in records["industry_profiles"])
    industry_coverage = {}
    for industry in sorted(industry_values, key=str.casefold):
        norm = " ".join(industry.casefold().split())
        matches = [item for item in knowledge if any(" ".join(value.casefold().split()) == norm for value in facets_by_item[item.id].get("industry", set()))]
        approved_matches = [item for item in matches if item.review_status == "approved"]
        approved_sources = {item.source_id for item in approved_matches if item.source_id}
        if not approved_matches:
            state = "no_approved_knowledge"
        elif len(approved_matches) < MIN_INDUSTRY_ITEMS or len(approved_sources) < MIN_INDUSTRY_SOURCES:
            state = "sparse"
        else:
            state = "adequate_by_minimum_count"
        industry_coverage[industry] = {"state": state, "total_records": len(matches), "approved_records": len(approved_matches), "distinct_approved_sources": len(approved_sources)}

    review_by_entity = {}
    for name, model in REVIEWABLE_MODELS.items():
        rows = records[name]
        review_by_entity[name] = _counts(getattr(row, "review_status", None) for row in rows)
    excluded_statuses = Counter(item.review_status for item in knowledge if item.review_status != "approved")
    usable_approved = [item for item in knowledge if item.review_status == "approved" and bool(item.evidence_classification) and item.evidence_classification != "hypothesis" and bool((item.summary or "").strip()) and len(_tokens(item.summary)) >= 5]

    return {
        "report_version": "knowledge_quality_audit.v1",
        "database": {"status": "available", "read_only": True, "as_of": as_of.isoformat()},
        "inventory": {
            "total_records": sum(entity_counts.values()),
            "entity_counts": entity_counts,
            "knowledge_items": {"total": entity_counts["knowledge_items"], "by_status": status_counts, "by_category": by_category,
                                "by_industry_facet": dict(sorted(by_industry.items())), "by_source": records_by_source},
            "sources": {"total": entity_counts["sources"]},
            "records_by_source": source_record_counts,
        },
        "provenance": {
            "knowledge_missing_or_invalid_source_reference": len(unlinked),
            "catalogue_records_missing_source_reference": dict(sorted(catalogue_unlinked.items())),
            "entity_types_without_direct_source_reference": ["industry_profiles", "color_palettes"],
            "source_records_missing_metadata": dict(sorted(missing_source_metadata.items())),
            "source_inspection_status": dict(sorted(source_inspection_status.items())),
            "evidence_classification_counts": dict(sorted(_counts(item.evidence_classification for item in knowledge).items())),
            "knowledge_items_missing_classification": sum(not item.evidence_classification for item in knowledge),
            "stale_source_verifications_over_730_days": stale_sources,
            "duplicate_or_conflict_candidates": duplicate_candidates,
            "source_authority_assessed": False,
        },
        "quality_findings": {
            "critical_issues": critical_findings,
            "recommended_improvements": recommended_findings,
            "informational_observations": informational_findings,
            "severity_counts": {"critical": len(critical_findings), "recommended": len(recommended_findings), "informational": len(informational_findings)},
        },
        "review": {"knowledge_status_counts": status_counts, "status_counts_by_entity": review_by_entity,
                   "prioritized_records": priorities, "prioritized_catalogue_records": catalogue_priorities,
                   "priority_semantics": "Human-review queue ordering based on workflow state and metadata completeness only; not factual accuracy."},
        "coverage": {"topics": topic_coverage, "industries": industry_coverage,
                     "industry_adequacy_rule": f"At least {MIN_INDUSTRY_ITEMS} approved records across {MIN_INDUSTRY_SOURCES} distinct source IDs; this is a coverage heuristic, not a quality verdict."},
        "retrieval_readiness": {
            "approved_items": status_counts.get("approved", 0),
            "approved_items_with_minimum_text": len(usable_approved),
            "approved_items_with_incomplete_source_reference": sum(item.review_status == "approved" for item in unlinked),
            "excluded_by_nonapproved_status": dict(sorted(excluded_statuses.items())),
            "approved_items_with_quality_concerns": sum(item.review_status == "approved" and bool(quality_by_item[item.id]) for item in knowledge),
            "approved_items_missing_classification": sum(item.review_status == "approved" and not item.evidence_classification for item in knowledge),
            "approved_hypotheses_excluded_from_evidence": sum(item.review_status == "approved" and item.evidence_classification == "hypothesis" for item in knowledge),
            "approved_items_missing_source_locator": sum(item.review_status == "approved" and not (item.source_locator or "").strip() for item in knowledge),
            "policy": "Creative evidence retrieval admits only approved, classified, non-hypothesis knowledge linked to a valid HTTP(S) source URL and item-level source locator; pending/rejected/archived items are excluded before relevance ranking.",
        },
        "limitations": ["Approval is not a source-authority verdict.", "Source metadata completeness does not establish truth or relevance.", "Coverage uses category/title/summary/facet metadata and may miss undocumented relationships.", "Duplicate findings are candidates for human inspection, not asserted duplicates."],
    }
