"""Cases-owned monitoring snapshots, feedback and verified labels."""

import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None

TABLES = {
    "monitoring_predictions": False,
    "monitoring_briefs": True,
    "feedback_submissions": True,
    "label_reviews": True,
    "review_assignments": False,
    "evaluation_runs": False,
}


def upgrade() -> None:
    schema = "cases" if op.get_context().dialect.name == "postgresql" else None
    for table, transaction_column in TABLES.items():
        columns = [
            sa.Column("id", sa.String(128), primary_key=True),
            sa.Column("data", sa.JSON(), nullable=False),
            sa.Column("version", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        ]
        if transaction_column:
            columns.append(sa.Column("transaction_id", sa.String(128), nullable=False))
        op.create_table(table, *columns, schema=schema)
        op.create_index(f"ix_{table}_created_at", table, ["created_at"], schema=schema)
        if transaction_column:
            op.create_index(f"ix_{table}_transaction_id", table, ["transaction_id"], schema=schema)


def downgrade() -> None:
    schema = "cases" if op.get_context().dialect.name == "postgresql" else None
    for table in reversed(TABLES):
        op.drop_table(table, schema=schema)
