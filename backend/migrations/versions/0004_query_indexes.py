"""Indexes for pending events, transaction states and case filters."""

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    postgres = op.get_context().dialect.name == "postgresql"
    for schema in ["ingestion", "scoring", "cases", "copilot"] if postgres else [None]:
        prefix = f"{schema}." if schema else ""
        op.execute(f"CREATE INDEX outbox_unpublished ON {prefix}outbox(created_at) "
                   "WHERE published_at IS NULL")
    prefix = "ingestion." if postgres else ""
    op.execute(f"CREATE INDEX transaction_processing ON {prefix}transactions "
               "((data->>'processing'),created_at)")
    prefix = "cases." if postgres else ""
    op.execute(f"CREATE INDEX case_filters ON {prefix}cases "
               "((data->>'status'),(data->>'priority'),(data->>'assignee'),created_at)")


def downgrade() -> None:
    postgres = op.get_context().dialect.name == "postgresql"
    op.drop_index("case_filters", table_name="cases", schema="cases" if postgres else None)
    op.drop_index("transaction_processing", table_name="transactions",
                  schema="ingestion" if postgres else None)
    for schema in ["ingestion", "scoring", "cases", "copilot"] if postgres else [None]:
        op.drop_index("outbox_unpublished", table_name="outbox", schema=schema)
