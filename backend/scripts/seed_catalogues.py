"""Load the reviewed source and pending-research catalogue fixtures idempotently.

Run from backend/ after applying migrations:
    python scripts/seed_catalogues.py
"""

import json
from datetime import date
from pathlib import Path
import sys

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from sqlalchemy import select

from app.db import SessionLocal
from app.models import DesignIntelligenceRecord, IndustryProfile, KnowledgeFacet, KnowledgeItem, Source, Technology

ROOT = BACKEND_ROOT.parent
SEEDS = ROOT / "data" / "seeds"


def read_seed(name: str) -> dict:
    with (SEEDS / name).open(encoding="utf-8") as file:
        return json.load(file)


def seed() -> tuple[int, int, int, int]:
    source_data = read_seed("source_catalogue.json")["sources"]
    technology_data = read_seed("technology_catalogue.json")["technologies"]
    knowledge_data = read_seed("knowledge_starters.json")["records"]
    industry_data = read_seed("industry_profiles.json")["profiles"]
    design_data = read_seed("design_intelligence_starters.json")["records"]
    created = {"sources": 0, "technologies": 0, "knowledge": 0, "industries": 0, "design_topics": 0}

    with SessionLocal() as db:
        source_by_url: dict[str, Source] = {}
        for row in source_data:
            source = db.scalar(select(Source).where(Source.url == row["url"]))
            if source is None:
                source_values = dict(row)
                if source_values.get("last_verified_date"):
                    source_values["last_verified_date"] = date.fromisoformat(source_values["last_verified_date"])
                source = Source(**source_values)
                db.add(source)
                db.flush()
                created["sources"] += 1
            else:
                # Fill metadata gaps without overwriting human-maintained source details.
                for field in ("license", "repository_revision", "last_verified_date"):
                    if row.get(field) is not None:
                        value = row[field]
                        if field == "last_verified_date":
                            value = date.fromisoformat(value)
                        if getattr(source, field) is None:
                            setattr(source, field, value)
                if row.get("research_metadata"):
                    source.research_metadata = {**row["research_metadata"], **(source.research_metadata or {})}
            source_by_url[row["url"]] = source

        for row in technology_data:
            existing_technology = db.scalar(select(Technology).where(Technology.name == row["name"]))
            source = source_by_url.get(row.get("source_url") or row.get("official_documentation_url"))
            if existing_technology is not None:
                if row.get("research_data"):
                    existing_technology.research_data = row["research_data"]
                if existing_technology.source_id is None and source is not None:
                    existing_technology.source_id = source.id
                continue
            db.add(
                Technology(
                    name=row["name"],
                    category=row["category"],
                    official_documentation_url=row.get("official_documentation_url"),
                    review_status=row.get("review_status", "pending_research"),
                    source_id=source.id if source else None,
                    research_data=row.get("research_data", {}),
                )
            )
            created["technologies"] += 1

        for row in knowledge_data:
            normalized = " ".join(row["title"].casefold().split())
            existing_item = db.scalar(select(KnowledgeItem).where(KnowledgeItem.normalized_title == normalized))
            if existing_item is not None:
                continue
            source = source_by_url.get(row.get("source_url"))
            item = KnowledgeItem(
                    title=row["title"],
                    normalized_title=normalized,
                    knowledge_type=row["knowledge_type"],
                    category=row["category"],
                    summary=row["summary"],
                    details=row.get("details"),
                    evidence_classification=row.get("evidence_classification"),
                    source_locator=row.get("source_locator"),
                    review_status="pending_review",
                    source_id=source.id if source else None,
                )
            db.add(item)
            db.flush()
            for facet_type, values in row.get("facets", {}).items():
                seen_values = set()
                for value in values:
                    normalized_value = " ".join(value.casefold().split())
                    if normalized_value in seen_values:
                        continue
                    seen_values.add(normalized_value)
                    db.add(KnowledgeFacet(knowledge_item_id=item.id, facet_type=facet_type,
                                          value=value, normalized_value=normalized_value))
            created["knowledge"] += 1

        for row in industry_data:
            profile = db.scalar(select(IndustryProfile).where(IndustryProfile.slug == row["slug"]))
            profile_data = dict(row.get("profile_data", {}))
            for pattern in profile_data.get("decision_patterns", []):
                pattern["evidence_item_ids"] = [
                    item.id for title in pattern.get("evidence_title_refs", [])
                    if (item := db.scalar(select(KnowledgeItem).where(
                        KnowledgeItem.normalized_title == " ".join(title.casefold().split())
                    ))) is not None
                ]
            if profile is not None:
                if not profile.profile_data and profile.review_status in {"pending_research", "pending_review"}:
                    profile.profile_data = profile_data
                    profile.review_status = row.get("review_status", "pending_research")
                continue
            db.add(
                IndustryProfile(
                    name=row["name"],
                    slug=row["slug"],
                    review_status=row.get("review_status", "pending_research"),
                    profile_data=profile_data,
                )
            )
            created["industries"] += 1

        for row in design_data:
            normalized = " ".join(row["title"].casefold().split())
            source = source_by_url.get(row.get("source_url"))
            exists = db.scalar(
                select(DesignIntelligenceRecord).where(
                    DesignIntelligenceRecord.domain == row["domain"],
                    DesignIntelligenceRecord.normalized_title == normalized,
                )
            )
            if exists is not None:
                if not exists.record_data and exists.review_status in {"pending_research", "pending_review"}:
                    exists.record_data = row.get("record_data", {})
                    exists.review_status = "pending_review"
                if exists.source_id is None and source is not None:
                    exists.source_id = source.id
                continue
            db.add(
                DesignIntelligenceRecord(
                    domain=row["domain"],
                    title=row["title"],
                    normalized_title=normalized,
                    record_data=row.get("record_data", {}),
                    review_status="pending_review",
                    source_id=source.id if source else None,
                )
            )
            created["design_topics"] += 1
        db.commit()
    return tuple(created.values())


if __name__ == "__main__":
    print("Created sources, technologies, knowledge topics, industries:", seed())
