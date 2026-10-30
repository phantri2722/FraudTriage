"""Versioned owner-local migrations; run once before owner processes start."""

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
    engine.dispose()


if __name__ == "__main__":
    main()
