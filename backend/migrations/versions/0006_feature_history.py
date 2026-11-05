"""Durable account history for online scoring, independent of model versions."""

import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    schema = "scoring" if op.get_context().dialect.name == "postgresql" else None
    op.create_table(
        "feature_history",
        sa.Column("account_token", sa.String(128), primary_key=True),
        sa.Column("state", sa.JSON(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("last_transaction_time", sa.DateTime(timezone=False), nullable=False),
        schema=schema,
    )


def downgrade() -> None:
    schema = "scoring" if op.get_context().dialect.name == "postgresql" else None
    op.drop_table("feature_history", schema=schema)
