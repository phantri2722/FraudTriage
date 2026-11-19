"""Manage all four service schemas in one application database."""

from typing import Any

from alembic import context
from app.auth.models import LoginAttempt, Session, User
from app.cases.models import Audit, Case
from app.copilot.models import BriefJob
from app.core.config import settings
from app.core.db import Inbox, Outbox
from app.ingestion.models import Transaction
from app.monitoring.models import (
    Assignment,
    BriefSnapshot,
    EvaluationRun,
    Feedback,
    LabelReview,
    Prediction,
)
from app.scoring.models import FeatureHistory, ScoringResult
from sqlalchemy import MetaData, create_engine, pool, text
from sqlalchemy.engine import Connection, make_url

config = context.config
url = config.get_main_option("sqlalchemy.url") or settings().database_url
external = config.attributes.get("connection")
dialect = external.dialect.name if external is not None else make_url(url).get_backend_name()
MODELS = {
    "ingestion": [Transaction],
    "scoring": [ScoringResult, FeatureHistory],
    "cases": [Case, Audit, User, Session, LoginAttempt, Prediction, BriefSnapshot,
              Feedback, LabelReview, Assignment, EvaluationRun],
    "copilot": [BriefJob],
}
target_metadata = MetaData()
for service, models in MODELS.items():
    schema = service if dialect == "postgresql" else None
    for model in [*models, Outbox, Inbox]:
        if (f"{schema}.{model.__tablename__}" if schema else model.__tablename__) in target_metadata.tables:
            continue
        copied = model.__table__.to_metadata(target_metadata, schema=schema)
        # Preserve explicit ORM index names when copying tables into their schemas.
        for original in model.__table__.indexes:
            for index in copied.indexes:
                if [c.name for c in index.columns] == [c.name for c in original.columns]:
                    index.name = str(original.name)

# pgvector DDL and expression/partial indexes are maintained explicitly in revisions.
MANUAL_TABLES = {"knowledge_builds", "knowledge_chunks"}
MANUAL_INDEXES = {"outbox_unpublished", "transaction_processing", "case_filters"}


def include_name(name: str | None, type_: str, parent_names: dict[str, Any]) -> bool:
    if type_ == "schema":
        return name is None or name in MODELS
    if type_ == "table":
        # Only inspect managed schemas; public also contains Alembic's own ledger.
        if dialect == "postgresql" and parent_names.get("schema_name") is None:
            return False
        return name not in MANUAL_TABLES
    return True


def include_object(
    obj: Any, name: str | None, type_: str, reflected: bool, compare_to: Any
) -> bool:
    return not (
        (type_ == "table" and name in MANUAL_TABLES)
        or (type_ == "index" and name in MANUAL_INDEXES)
    )


def run(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        include_name=include_name,
        include_object=include_object,
        compare_type=True,
        include_schemas=(dialect == "postgresql"),
    )
    with context.begin_transaction():
        if connection.dialect.name == "postgresql":
            connection.execute(text("SELECT pg_advisory_xact_lock(928417)"))
        context.run_migrations()


if context.is_offline_mode():
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()
elif external is not None:
    run(external)
else:
    engine = create_engine(url, poolclass=pool.NullPool)
    try:
        with engine.begin() as connection:
            run(connection)
    finally:
        engine.dispose()
