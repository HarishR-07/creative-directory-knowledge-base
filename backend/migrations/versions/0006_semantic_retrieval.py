"""Add filter facets, knowledge chunks, and provider-aware embeddings."""

from alembic import op
import sqlalchemy as sa

from app.retrieval.types import VectorData

revision = "0006_semantic_retrieval"
down_revision = "0005_align_source_index"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if op.get_context().dialect.name == "postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.create_table(
        "knowledge_facets",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("knowledge_item_id", sa.String(length=36), sa.ForeignKey("knowledge_items.id", ondelete="CASCADE"), nullable=False),
        sa.Column("facet_type", sa.String(length=32), nullable=False),
        sa.Column("value", sa.String(length=180), nullable=False),
        sa.Column("normalized_value", sa.String(length=180), nullable=False),
        sa.UniqueConstraint("knowledge_item_id", "facet_type", "normalized_value", name="uq_knowledge_facet_value"),
    )
    op.create_index("ix_knowledge_facets_knowledge_item_id", "knowledge_facets", ["knowledge_item_id"])
    op.create_index("ix_knowledge_facets_facet_type", "knowledge_facets", ["facet_type"])
    op.create_index("ix_knowledge_facets_normalized_value", "knowledge_facets", ["normalized_value"])

    op.create_table(
        "knowledge_chunks",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("knowledge_item_id", sa.String(length=36), sa.ForeignKey("knowledge_items.id", ondelete="CASCADE"), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("knowledge_item_id", "chunk_index", name="uq_knowledge_chunk_position"),
    )
    op.create_index("ix_knowledge_chunks_knowledge_item_id", "knowledge_chunks", ["knowledge_item_id"])
    op.create_index("ix_knowledge_chunks_content_hash", "knowledge_chunks", ["content_hash"])

    op.create_table(
        "embeddings",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("knowledge_chunk_id", sa.String(length=36), sa.ForeignKey("knowledge_chunks.id", ondelete="CASCADE"), nullable=False),
        sa.Column("provider_name", sa.String(length=80), nullable=False),
        sa.Column("model_name", sa.String(length=160), nullable=False),
        sa.Column("dimensions", sa.Integer(), nullable=False),
        sa.Column("vector_data", VectorData(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("knowledge_chunk_id", "provider_name", "model_name", name="uq_embedding_chunk_provider_model"),
    )
    op.create_index("ix_embeddings_knowledge_chunk_id", "embeddings", ["knowledge_chunk_id"])
    op.create_index("ix_embeddings_provider_name", "embeddings", ["provider_name"])
    op.create_index("ix_embeddings_model_name", "embeddings", ["model_name"])


def downgrade() -> None:
    op.drop_index("ix_embeddings_model_name", table_name="embeddings")
    op.drop_index("ix_embeddings_provider_name", table_name="embeddings")
    op.drop_index("ix_embeddings_knowledge_chunk_id", table_name="embeddings")
    op.drop_table("embeddings")
    op.drop_index("ix_knowledge_chunks_content_hash", table_name="knowledge_chunks")
    op.drop_index("ix_knowledge_chunks_knowledge_item_id", table_name="knowledge_chunks")
    op.drop_table("knowledge_chunks")
    op.drop_index("ix_knowledge_facets_normalized_value", table_name="knowledge_facets")
    op.drop_index("ix_knowledge_facets_facet_type", table_name="knowledge_facets")
    op.drop_index("ix_knowledge_facets_knowledge_item_id", table_name="knowledge_facets")
    op.drop_table("knowledge_facets")
