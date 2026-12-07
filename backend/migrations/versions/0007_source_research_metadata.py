"""Add research provenance fields to sources."""

from alembic import op
import sqlalchemy as sa

revision = "0007_source_research_metadata"
down_revision = "0006_semantic_retrieval"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("technologies", sa.Column("research_data", sa.JSON(), nullable=True))
    op.add_column("sources", sa.Column("license", sa.String(length=120), nullable=True))
    op.add_column("sources", sa.Column("repository_revision", sa.String(length=64), nullable=True))
    op.add_column("sources", sa.Column("last_verified_date", sa.Date(), nullable=True))
    op.add_column("sources", sa.Column("research_metadata", sa.JSON(), nullable=True))


def downgrade() -> None:
    op.drop_column("technologies", "research_data")
    op.drop_column("sources", "research_metadata")
    op.drop_column("sources", "last_verified_date")
    op.drop_column("sources", "repository_revision")
    op.drop_column("sources", "license")
