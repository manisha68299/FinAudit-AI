"""create the three tables"""
import sqlalchemy as sa
from alembic import op

revision = "001"
down_revision = None


def pk():
    return sa.Column("id", sa.Integer, primary_key=True)


def col(name, kind, **extra):
    return sa.Column(name, kind, nullable=False, **extra)


def upgrade():
    op.create_table("statements", pk(), col("filename", sa.String(255)),
                    col("period", sa.String(10), unique=True), col("line_items", sa.JSON))
    op.create_table("anomalies", pk(), col("period", sa.String(10), index=True),
                    col("item", sa.String(255)), col("change_pct", sa.Float),
                    col("from_value", sa.Float), col("to_value", sa.Float),
                    col("risk", sa.String(10)))
    op.create_table("audit_memos", pk(), col("period", sa.String(10), index=True),
                    col("content", sa.Text),
                    col("created_at", sa.DateTime, server_default=sa.func.now()))


def downgrade():
    for table in ("audit_memos", "anomalies", "statements"):
        op.drop_table(table)
