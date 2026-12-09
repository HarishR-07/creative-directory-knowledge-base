"""Add typed evidence and an item-level source locator."""

from alembic import op
import sqlalchemy as sa

revision = "0008_knowledge_evidence_classification"
down_revision = "0007_source_research_metadata"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("knowledge_items", sa.Column("evidence_classification", sa.String(length=40), nullable=True))
    op.add_column("knowledge_items", sa.Column("source_locator", sa.String(length=500), nullable=True))
    op.create_index("ix_knowledge_items_evidence_classification", "knowledge_items", ["evidence_classification"])


def downgrade() -> None:
    op.drop_index("ix_knowledge_items_evidence_classification", table_name="knowledge_items")
    op.drop_column("knowledge_items", "source_locator")
    op.drop_column("knowledge_items", "evidence_classification")
