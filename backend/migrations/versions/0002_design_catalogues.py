"""Add initial technology and industry catalogues."""

from alembic import op
import sqlalchemy as sa

revision = "0002_design_catalogues"
down_revision = "0001_initial_core"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "technologies",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("category", sa.String(length=100), nullable=False),
        sa.Column("official_documentation_url", sa.String(length=2048), nullable=True),
        sa.Column("review_status", sa.String(length=32), nullable=False),
        sa.Column("source_id", sa.String(length=36), sa.ForeignKey("sources.id", ondelete="SET NULL"), nullable=True),
        sa.UniqueConstraint("name", name="uq_technologies_name"),
    )
    op.create_index("ix_technologies_name", "technologies", ["name"])
    op.create_index("ix_technologies_category", "technologies", ["category"])
    op.create_index("ix_technologies_review_status", "technologies", ["review_status"])

    op.create_table(
        "industry_profiles",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("slug", sa.String(length=180), nullable=False),
        sa.Column("review_status", sa.String(length=32), nullable=False),
        sa.Column("profile_data", sa.JSON(), nullable=False),
        sa.UniqueConstraint("name", name="uq_industry_profiles_name"),
        sa.UniqueConstraint("slug", name="uq_industry_profiles_slug"),
    )
    op.create_index("ix_industry_profiles_name", "industry_profiles", ["name"])
    op.create_index("ix_industry_profiles_slug", "industry_profiles", ["slug"])
    op.create_index("ix_industry_profiles_review_status", "industry_profiles", ["review_status"])


def downgrade() -> None:
    op.drop_index("ix_industry_profiles_review_status", table_name="industry_profiles")
    op.drop_index("ix_industry_profiles_slug", table_name="industry_profiles")
    op.drop_index("ix_industry_profiles_name", table_name="industry_profiles")
    op.drop_table("industry_profiles")
    op.drop_index("ix_technologies_review_status", table_name="technologies")
    op.drop_index("ix_technologies_category", table_name="technologies")
    op.drop_index("ix_technologies_name", table_name="technologies")
    op.drop_table("technologies")
