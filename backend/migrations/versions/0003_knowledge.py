"""Copilot knowledge store with pgvector and lexical indexes."""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if op.get_context().dialect.name != "postgresql":
        return
    op.execute(
        "CREATE TABLE copilot.knowledge_builds (index_id text PRIMARY KEY, "
        "active boolean NOT NULL DEFAULT false, metadata jsonb NOT NULL, "
        "created_at timestamptz NOT NULL DEFAULT now())"
    )
    op.execute("CREATE UNIQUE INDEX knowledge_one_active ON copilot.knowledge_builds(active) WHERE active")
    op.execute(
        "CREATE TABLE copilot.knowledge_chunks (chunk_id text PRIMARY KEY, "
        "index_id text NOT NULL REFERENCES copilot.knowledge_builds(index_id), "
        "document_id text NOT NULL, source text NOT NULL, heading text NOT NULL, "
        "content text NOT NULL, embedding vector(768) NOT NULL, "
        "search tsvector GENERATED ALWAYS AS (to_tsvector('simple', content)) STORED)"
    )
    op.execute(
        "CREATE INDEX knowledge_dense ON copilot.knowledge_chunks USING hnsw (embedding vector_cosine_ops)"
    )
    op.execute("CREATE INDEX knowledge_lexical ON copilot.knowledge_chunks USING gin(search)")
    op.execute("CREATE INDEX knowledge_version ON copilot.knowledge_chunks(index_id)")


def downgrade() -> None:
    if op.get_context().dialect.name == "postgresql":
        op.drop_table("knowledge_chunks", schema="copilot")
        op.drop_table("knowledge_builds", schema="copilot")
