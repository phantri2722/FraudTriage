"""Service schemas, domain records, transactional outboxes and consumer inboxes."""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

DOMAINS = {
    "ingestion": "transactions",
    "scoring": "scoring_results",
    "cases": "cases",
    "copilot": "brief_jobs",
}


def upgrade() -> None:
    postgres = op.get_context().dialect.name == "postgresql"
    for service, table in DOMAINS.items():
        schema = service if postgres else None
        if schema:
            op.execute(sa.schema.CreateSchema(schema))
        op.create_table(
            table,
            sa.Column("id", sa.String(128), primary_key=True),
            sa.Column("data", sa.JSON(), nullable=False),
            sa.Column("version", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            schema=schema,
        )
        op.create_index(f"ix_{table}_created_at", table, ["created_at"], schema=schema)
        # SQLite is only a flat-schema test fallback; PostgreSQL owns four copies.
        if not postgres and service != "ingestion":
            continue
        op.create_table(
            "outbox",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("event", sa.JSON(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
            schema=schema,
        )
        op.create_index("ix_outbox_published_at", "outbox", ["published_at"], schema=schema)
        op.create_table(
            "inbox",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("processed_at", sa.DateTime(timezone=True), nullable=False),
            schema=schema,
        )


def downgrade() -> None:
    postgres = op.get_context().dialect.name == "postgresql"
    for service, table in reversed(list(DOMAINS.items())):
        schema = service if postgres else None
        if postgres or service == "ingestion":
            op.drop_table("inbox", schema=schema)
            op.drop_table("outbox", schema=schema)
        op.drop_table(table, schema=schema)
        if schema:
            op.execute(sa.schema.DropSchema(schema))
