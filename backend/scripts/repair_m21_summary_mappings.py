"""Narrow four saved WCAG summary citations to their normative criteria.

Run from backend with --apply. No review or rights fields are changed.
"""
import argparse
import json
import sqlite3
from pathlib import Path

DATABASE = Path(__file__).resolve().parents[1] / "creative_directory_m21_dev.db"
TARGETS = {
    "0624755f-ef8e-4bef-a924-aba7a7ea6754": "headings-and-labels",
    "14a35963-2817-4b63-937a-c13ff22d7714": "use-of-color",
    "82d71e6f-0494-4106-aded-d0b216952588": "reflow",
    "84d89175-05f2-4ab5-8b0f-97a489e1f25c": "resize-text",
}


def narrow_summary(metadata, item_id, anchor):
    """Return whether the existing direct summary mapping was narrowed."""
    envelope = metadata["knowledge_evidence"][item_id]
    provenance = envelope["provenance"]
    sources = {source["key"]: source for source in provenance["sources"]}
    standard = sources["standard"]
    if (standard["url"] != "https://www.w3.org/TR/WCAG22/#" + anchor
            or standard["source_kind"] != "official_specification"):
        raise ValueError("Unexpected normative source")
    claims = [claim for claim in provenance["claims"] if claim["path"] == "summary"]
    if len(claims) != 1 or claims[0]["basis"] != "verified_fact":
        raise ValueError("Unexpected summary mapping")
    keys = claims[0]["source_keys"]
    if keys == ["standard"]:
        return False
    if keys != ["standard", "guidance"] or sources["guidance"]["source_kind"] != "official_documentation":
        raise ValueError("Unexpected citation keys")
    claims[0]["source_keys"] = ["standard"]
    return True


def apply(database):
    # mode=rw prevents accidental creation of a new database.
    with sqlite3.connect(database.resolve().as_uri() + "?mode=rw", uri=True) as db:
        db.execute("BEGIN IMMEDIATE")
        changes = 0
        for item_id, anchor in TARGETS.items():
            row = db.execute(
                "SELECT k.review_status,k.evidence_classification,s.id,s.research_metadata "
                "FROM knowledge_items k JOIN sources s ON s.id=k.source_id WHERE k.id=?",
                (item_id,),
            ).fetchone()
            if not row or row[:2] != ("pending_review", "standard_or_regulation"):
                raise ValueError("Unexpected item state")
            metadata = json.loads(row[3])
            if narrow_summary(metadata, item_id, anchor):
                db.execute("UPDATE sources SET research_metadata=? WHERE id=?",
                           (json.dumps(metadata), row[2]))
                changes += 1
        return changes


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true", required=True)
    parser.parse_args()
    print(f"Updated {apply(DATABASE)} summary mappings")
