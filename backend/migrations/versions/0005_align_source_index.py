"""Remove redundant uniqueness from the source-name index."""

from alembic import op

revision = "0005_align_source_index"
down_revision = "0004_ingestion_audit"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # The uq_sources_name constraint remains the uniqueness guarantee.
    op.drop_index("ix_sources_name", table_name="sources")
    op.create_index("ix_sources_name", "sources", ["name"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_sources_name", table_name="sources")
    op.create_index("ix_sources_name", "sources", ["name"], unique=True)
