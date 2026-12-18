"""Explicitly import a typography transfer into an administrator-selected database."""
import argparse
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.typography_transfer import CatalogueTransfer, import_catalogue


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database-url", required=True, help="URL of the existing migrated database")
    parser.add_argument("--actor", required=True, help="Identity recorded in the audit log")
    parser.add_argument("--file", type=Path, default=Path(__file__).resolve().parents[2] / "data/seeds/typography_catalogue.v1.json")
    args = parser.parse_args()
    document = CatalogueTransfer.model_validate_json(args.file.read_text(encoding="utf-8"))
    engine = create_engine(args.database_url)
    try:
        with Session(engine) as db:
            result = import_catalogue(db, document, args.actor)
            print(f"Created {len(result['created'])}; unchanged {len(result['unchanged'])}")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
