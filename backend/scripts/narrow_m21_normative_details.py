"""Narrow four pending M21 detail fields to normative WCAG statements.

Run with --apply against the local development database only.
"""
import argparse
import json
import sqlite3
from pathlib import Path

DATABASE = Path(__file__).resolve().parents[1] / "creative_directory_m21_dev.db"
REVISIONS = {
    "0624755f-ef8e-4bef-a924-aba7a7ea6754": (
        "headings-and-labels",
        "When headings or labels are provided, make their wording identify the topic or purpose. Check the wording in context with the content or control it describes. This criterion does not prescribe a visual style.",
        "SC 2.4.6 requires headings and labels to describe their topic or purpose. Its wording does not specify a visual style.",
    ),
    "14a35963-2817-4b63-937a-c13ff22d7714": (
        "use-of-color",
        "Where color communicates a state or prompts a response, provide another visual indication such as text or a shape. Evaluate the actual information and distinguish this criterion from text contrast requirements.",
        "SC 1.4.1 also covers prompting a response and distinguishing a visual element. Color cannot be the only visual means of conveying that information.",
    ),
    "82d71e6f-0494-4106-aded-d0b216952588": (
        "reflow",
        "For horizontally scrolling content the criterion uses a height equivalent to 256 CSS pixels. Parts requiring two-dimensional layout for usage or meaning have an exception. Test content and controls at the relevant size and assess any exception individually.",
        "For horizontally scrolling content SC 1.4.10 uses a height equivalent to 256 CSS pixels. Parts that require two-dimensional layout for usage or meaning are excepted.",
    ),
    "84d89175-05f2-4ab5-8b0f-97a489e1f25c": (
        "resize-text",
        "Test text and text-based controls at increased size. The criterion excepts captions and images of text. Check that content and controls remain usable when the user agent scales text.",
        "SC 1.4.4 excepts captions and images of text. Other text must be resizable without assistive technology up to 200 percent without loss of content or functionality.",
    ),
}


def revise(item_id, details, metadata):
    anchor, old, new = REVISIONS[item_id]
    envelope = metadata["knowledge_evidence"][item_id]["provenance"]
    sources = {s["key"]: s for s in envelope["sources"]}
    if sources["standard"]["url"] != "https://www.w3.org/TR/WCAG22/#" + anchor:
        raise ValueError("Unexpected standard")
    claims = [c for c in envelope["claims"] if c["path"] == "attributes.details"]
    if len(claims) != 1 or claims[0]["basis"] != "verified_fact":
        raise ValueError("Unexpected details mapping")
    if details == new and claims[0]["source_keys"] == ["standard"]:
        return new, False
    if details != old or claims[0]["source_keys"] != ["standard", "guidance"]:
        raise ValueError("Unexpected existing content")
    claims[0]["source_keys"] = ["standard"]
    return new, True


def apply(database):
    with sqlite3.connect(database.resolve().as_uri() + "?mode=rw", uri=True) as db:
        db.execute("BEGIN IMMEDIATE")
        changes = 0
        for item_id in REVISIONS:
            row = db.execute(
                "SELECT k.review_status,k.evidence_classification,k.details,s.id,s.research_metadata "
                "FROM knowledge_items k JOIN sources s ON s.id=k.source_id WHERE k.id=?", (item_id,)
            ).fetchone()
            if not row or row[:2] != ("pending_review", "standard_or_regulation"):
                raise ValueError("Unexpected item status or classification")
            metadata = json.loads(row[4])
            details, changed = revise(item_id, row[2], metadata)
            if changed:
                db.execute("UPDATE knowledge_items SET details=? WHERE id=?", (details, item_id))
                db.execute("UPDATE sources SET research_metadata=? WHERE id=?", (json.dumps(metadata), row[3]))
                changes += 1
        return changes


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true", required=True)
    parser.parse_args()
    print(f"Updated {apply(DATABASE)} records")
