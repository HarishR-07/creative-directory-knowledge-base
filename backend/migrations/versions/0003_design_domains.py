"""Add structured colour, design, and reference records."""

from alembic import op
import sqlalchemy as sa

revision = "0003_design_domains"
down_revision = "0002_design_catalogues"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "design_intelligence_records",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("domain", sa.String(length=80), nullable=False),
        sa.Column("title", sa.String(length=240), nullable=False),
        sa.Column("normalized_title", sa.String(length=240), nullable=False),
        sa.Column("record_data", sa.JSON(), nullable=False),
        sa.Column("review_status", sa.String(length=32), nullable=False),
        sa.Column("source_id", sa.String(length=36), sa.ForeignKey("sources.id", ondelete="SET NULL"), nullable=True),
        sa.UniqueConstraint("domain", "normalized_title", name="uq_design_record_domain_title"),
    )
    op.create_index("ix_design_intelligence_records_domain", "design_intelligence_records", ["domain"])
    op.create_index("ix_design_intelligence_records_review_status", "design_intelligence_records", ["review_status"])
    op.create_table(
        "color_palettes",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("name", sa.String(length=200), nullable=False, unique=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("industry", sa.String(length=120), nullable=True),
        sa.Column("brand_personality", sa.String(length=240), nullable=True),
        sa.Column("intended_context", sa.Text(), nullable=True),
        sa.Column("review_status", sa.String(length=32), nullable=False),
    )
    op.create_index("ix_color_palettes_name", "color_palettes", ["name"])
    op.create_index("ix_color_palettes_industry", "color_palettes", ["industry"])
    op.create_index("ix_color_palettes_review_status", "color_palettes", ["review_status"])
    op.create_table(
        "color_swatches",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("palette_id", sa.String(length=36), sa.ForeignKey("color_palettes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=True),
        sa.Column("hex_value", sa.String(length=7), nullable=False),
        sa.Column("rgb_r", sa.Integer(), nullable=False),
        sa.Column("rgb_g", sa.Integer(), nullable=False),
        sa.Column("rgb_b", sa.Integer(), nullable=False),
        sa.Column("hsl_h", sa.Float(), nullable=True),
        sa.Column("hsl_s", sa.Float(), nullable=True),
        sa.Column("hsl_l", sa.Float(), nullable=True),
        sa.Column("color_role", sa.String(length=80), nullable=False),
        sa.Column("intended_use", sa.Text(), nullable=True),
    )
    op.create_index("ix_color_swatches_palette_id", "color_swatches", ["palette_id"])
    op.create_table(
        "design_examples",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("name", sa.String(length=240), nullable=False),
        sa.Column("url", sa.String(length=2048), nullable=False, unique=True),
        sa.Column("source_id", sa.String(length=36), sa.ForeignKey("sources.id", ondelete="SET NULL"), nullable=True),
        sa.Column("industry", sa.String(length=120), nullable=True),
        sa.Column("review_status", sa.String(length=32), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_design_examples_url", "design_examples", ["url"])
    op.create_index("ix_design_examples_industry", "design_examples", ["industry"])
    op.create_index("ix_design_examples_review_status", "design_examples", ["review_status"])
    op.create_table(
        "design_observations",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("example_id", sa.String(length=36), sa.ForeignKey("design_examples.id", ondelete="CASCADE"), nullable=False),
        sa.Column("observation_type", sa.String(length=80), nullable=False),
        sa.Column("observation", sa.Text(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("verified", sa.Boolean(), nullable=False),
    )
    op.create_index("ix_design_observations_example_id", "design_observations", ["example_id"])


def downgrade() -> None:
    op.drop_index("ix_design_observations_example_id", table_name="design_observations")
    op.drop_table("design_observations")
    op.drop_index("ix_design_examples_review_status", table_name="design_examples")
    op.drop_index("ix_design_examples_industry", table_name="design_examples")
    op.drop_index("ix_design_examples_url", table_name="design_examples")
    op.drop_table("design_examples")
    op.drop_index("ix_color_swatches_palette_id", table_name="color_swatches")
    op.drop_table("color_swatches")
    op.drop_index("ix_color_palettes_review_status", table_name="color_palettes")
    op.drop_index("ix_color_palettes_industry", table_name="color_palettes")
    op.drop_index("ix_color_palettes_name", table_name="color_palettes")
    op.drop_table("color_palettes")
    op.drop_index("ix_design_intelligence_records_review_status", table_name="design_intelligence_records")
    op.drop_index("ix_design_intelligence_records_domain", table_name="design_intelligence_records")
    op.drop_table("design_intelligence_records")
