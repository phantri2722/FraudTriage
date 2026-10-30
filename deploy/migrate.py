"""Versioned owner-local migrations; run once before owner processes start."""

from app.auth.models import LoginAttempt, Session, User
from app.cases.models import Audit
from app.core.config import settings
from app.core.db import Base, Inbox, Outbox, Record, database
from sqlalchemy import text


def main():
    engine, _ = database(settings().database_url)
    with engine.begin() as connection:
        connection.execute(text("SELECT pg_advisory_xact_lock(928417)"))
        connection.execute(text("CREATE TABLE IF NOT EXISTS schema_migrations "
                                "(version integer PRIMARY KEY, applied_at timestamptz DEFAULT now())"))
        if not connection.scalar(text("SELECT version FROM schema_migrations WHERE version=1")):
            Base.metadata.create_all(connection, tables=[Record.__table__, Outbox.__table__,
                                                        Inbox.__table__])
            connection.execute(text("INSERT INTO schema_migrations(version) VALUES (1)"))
        if settings().service == "cases" and not connection.scalar(
            text("SELECT version FROM schema_migrations WHERE version=2")
        ):
            Audit.__table__.create(connection, checkfirst=True)
            connection.execute(text("INSERT INTO schema_migrations(version) VALUES (2)"))
        if settings().service == "copilot" and not connection.scalar(
            text("SELECT version FROM schema_migrations WHERE version=3")
        ):
            connection.execute(text("CREATE TABLE knowledge_builds (index_id text PRIMARY KEY, "
                "active boolean NOT NULL DEFAULT false, metadata jsonb NOT NULL, "
                "created_at timestamptz NOT NULL DEFAULT now())"))
            connection.execute(text("CREATE UNIQUE INDEX knowledge_one_active "
                                    "ON knowledge_builds(active) WHERE active"))
            connection.execute(text("CREATE TABLE knowledge_chunks (chunk_id text PRIMARY KEY, "
                "index_id text NOT NULL REFERENCES knowledge_builds(index_id), "
                "document_id text NOT NULL, source text NOT NULL, heading text NOT NULL, "
                "content text NOT NULL, embedding vector(768) NOT NULL, "
                "search tsvector GENERATED ALWAYS AS (to_tsvector('simple', content)) STORED)"))
            connection.execute(text("CREATE INDEX knowledge_dense ON knowledge_chunks "
                                    "USING hnsw (embedding vector_cosine_ops)"))
            connection.execute(text("CREATE INDEX knowledge_lexical ON knowledge_chunks USING gin(search)"))
            connection.execute(text("CREATE INDEX knowledge_version ON knowledge_chunks(index_id)"))
            connection.execute(text("INSERT INTO schema_migrations(version) VALUES (3)"))
        if not connection.scalar(text("SELECT version FROM schema_migrations WHERE version=4")):
            connection.execute(text("CREATE INDEX IF NOT EXISTS outbox_unpublished "
                                    "ON outbox(created_at) WHERE published_at IS NULL"))
            connection.execute(text("CREATE INDEX IF NOT EXISTS record_processing "
                                    "ON records((data->>'processing'),created_at)"))
            if settings().service == "cases":
                connection.execute(text("CREATE INDEX IF NOT EXISTS case_filters ON records "
                    "((data->>'status'),(data->>'priority'),(data->>'assignee'),created_at)"))
            connection.execute(text("INSERT INTO schema_migrations(version) VALUES (4)"))
        if settings().service == "cases" and not connection.scalar(
            text("SELECT version FROM schema_migrations WHERE version=5")
        ):
            Base.metadata.create_all(connection, tables=[User.__table__, Session.__table__, LoginAttempt.__table__])
            connection.execute(text("INSERT INTO schema_migrations(version) VALUES (5)"))
    engine.dispose()


if __name__ == "__main__":
    main()
