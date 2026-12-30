"""add tables for the company flow (old tables are not touched)"""
import sqlalchemy as sa
from alembic import op

revision = "002"
down_revision = "001"


def upgrade():
    op.create_table(
        "company_statements",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("company", sa.String(100), nullable=False),
        sa.Column("period", sa.String(30), nullable=False),
        sa.Column("rows", sa.JSON, nullable=False),
        sa.UniqueConstraint("company", "period"))
    op.create_table(
        "reviews",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("company", sa.String(100), nullable=False),
        sa.Column("result", sa.JSON, nullable=False),
        sa.Column("memo", sa.Text),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()))


def downgrade():
    op.drop_table("reviews")
    op.drop_table("company_statements")