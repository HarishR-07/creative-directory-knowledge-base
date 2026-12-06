"""Create sources, knowledge items, and review history."""

from alembic import op
import sqlalchemy as sa

revision = "0001_initial_core"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "sources",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("name", sa.String(length=240), nullable=False),
        sa.Column("url", sa.String(length=2048), nullable=True),
        sa.Column("source_type", sa.String(length=64), nullable=False),
        sa.Column("usage_notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("name", name="uq_sources_name"),
    )
    op.create_index("ix_sources_name", "sources", ["name"], unique=True)

    op.create_table(
        "knowledge_items",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("normalized_title", sa.String(length=300), nullable=False),
        sa.Column("knowledge_type", sa.String(length=64), nullable=False),
        sa.Column("category", sa.String(length=120), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("details", sa.Text(), nullable=True),
        sa.Column("review_status", sa.String(length=32), nullable=False),
        sa.Column("source_id", sa.String(length=36), sa.ForeignKey("sources.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("normalized_title", name="uq_knowledge_normalized_title"),
    )
    op.create_index("ix_knowledge_items_title", "knowledge_items", ["title"])
    op.create_index("ix_knowledge_items_normalized_title", "knowledge_items", ["normalized_title"])
    op.create_index("ix_knowledge_items_category", "knowledge_items", ["category"])
    op.create_index("ix_knowledge_items_review_status", "knowledge_items", ["review_status"])

    op.create_table(
        "review_history",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("knowledge_item_id", sa.String(length=36), sa.ForeignKey("knowledge_items.id", ondelete="CASCADE"), nullable=False),
        sa.Column("previous_status", sa.String(length=32), nullable=False),
        sa.Column("new_status", sa.String(length=32), nullable=False),
        sa.Column("actor", sa.String(length=120), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_review_history_knowledge_item_id", "review_history", ["knowledge_item_id"])


def downgrade() -> None:
    op.drop_index("ix_review_history_knowledge_item_id", table_name="review_history")
    op.drop_table("review_history")
    op.drop_index("ix_knowledge_items_review_status", table_name="knowledge_items")
    op.drop_index("ix_knowledge_items_category", table_name="knowledge_items")
    op.drop_index("ix_knowledge_items_normalized_title", table_name="knowledge_items")
    op.drop_index("ix_knowledge_items_title", table_name="knowledge_items")
    op.drop_table("knowledge_items")
    op.drop_index("ix_sources_name", table_name="sources")
    op.drop_table("sources")
