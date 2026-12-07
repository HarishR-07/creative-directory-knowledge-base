"""Integration checks for migration 0007 on an isolated SQLite database."""

import os
from pathlib import Path
import tempfile
import unittest

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, select
from sqlalchemy.orm import Session

from app.models import Source, Technology

BACKEND_ROOT = Path(__file__).resolve().parents[1]


class SourceResearchMigrationTests(unittest.TestCase):
    def test_upgrade_metadata_round_trip_and_downgrade(self) -> None:
        previous_database_url = os.environ.get("DATABASE_URL")
        with tempfile.TemporaryDirectory() as temp_dir:
            database_url = f"sqlite:///{(Path(temp_dir) / 'migration-test.sqlite').as_posix()}"
            os.environ["DATABASE_URL"] = database_url
            config = Config(str(BACKEND_ROOT / "alembic.ini"))
            config.set_main_option("script_location", str(BACKEND_ROOT / "migrations"))
            try:
                command.upgrade(config, "head")
                engine = create_engine(database_url)
                try:
                    source_columns = {column["name"] for column in inspect(engine).get_columns("sources")}
                    technology_columns = {column["name"] for column in inspect(engine).get_columns("technologies")}
                    self.assertTrue({"license", "repository_revision", "last_verified_date", "research_metadata"}.issubset(source_columns))
                    self.assertIn("research_data", technology_columns)

                    with Session(engine) as session:
                        source = Source(
                            name="Migration test source",
                            url="https://example.invalid/research",
                            source_type="external_agent_skill_repository",
                            license="MIT",
                            repository_revision="a" * 40,
                            research_metadata={"topics": ["motion"]},
                        )
                        technology = Technology(
                            name="Migration test technology",
                            category="test",
                            research_data={"review_status": "pending_review"},
                        )
                        session.add_all([source, technology])
                        session.commit()
                        loaded_source = session.scalar(select(Source).where(Source.name == source.name))
                        loaded_technology = session.scalar(select(Technology).where(Technology.name == technology.name))
                        self.assertEqual(loaded_source.license, "MIT")
                        self.assertEqual(loaded_source.research_metadata, {"topics": ["motion"]})
                        self.assertEqual(loaded_technology.research_data, {"review_status": "pending_review"})
                finally:
                    engine.dispose()

                command.downgrade(config, "0006_semantic_retrieval")
                engine = create_engine(database_url)
                try:
                    source_columns = {column["name"] for column in inspect(engine).get_columns("sources")}
                    technology_columns = {column["name"] for column in inspect(engine).get_columns("technologies")}
                    self.assertTrue({"license", "repository_revision", "last_verified_date", "research_metadata"}.isdisjoint(source_columns))
                    self.assertNotIn("research_data", technology_columns)
                finally:
                    engine.dispose()
            finally:
                if previous_database_url is None:
                    os.environ.pop("DATABASE_URL", None)
                else:
                    os.environ["DATABASE_URL"] = previous_database_url


if __name__ == "__main__":
    unittest.main()
