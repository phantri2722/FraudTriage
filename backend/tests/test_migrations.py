"""Migration lifecycle and event boundaries, using isolated test databases."""

import io
import os
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError

ROOT = Path(__file__).resolve().parents[2]
POSTGRES_URL = os.getenv("TEST_MIGRATION_DATABASE_URL")
SCHEMAS = {"ingestion", "scoring", "cases", "copilot"}


@pytest.fixture
def engine(tmp_path):
    if not POSTGRES_URL:
        engine = create_engine(f"sqlite:///{tmp_path / 'migrations.db'}")
        yield engine
        engine.dispose()
        return

    # Never migrate the supplied database: use it only to provision an isolated test DB.
    admin = create_engine(POSTGRES_URL, isolation_level="AUTOCOMMIT")
    name = f"migration_test_{uuid4().hex}"
    with admin.connect() as connection:
        connection.execute(text(f'CREATE DATABASE "{name}"'))
    engine = create_engine(make_url(POSTGRES_URL).set(database=name))
    try:
        with engine.begin() as connection:
            connection.execute(text("CREATE EXTENSION vector"))
        yield engine
    finally:
        engine.dispose()
        with admin.connect() as connection:
            connection.execute(text(f'DROP DATABASE "{name}" WITH (FORCE)'))
        admin.dispose()


def config_for(connection):
    config = Config(str(ROOT / "alembic.ini"))
    config.attributes["connection"] = connection
    return config


def test_upgrade_repeat_check_downgrade_and_upgrade(engine):
    with engine.begin() as connection:
        config = config_for(connection)
        command.upgrade(config, "head")
        command.upgrade(config, "head")
        assert connection.scalar(text("SELECT version_num FROM alembic_version")) == "0005"
        postgres = connection.dialect.name == "postgresql"
        expected = {
            "ingestion": {"transactions", "outbox", "inbox"},
            "scoring": {"scoring_results", "outbox", "inbox"},
            "cases": {"cases", "case_audit", "auth_users", "auth_sessions", "auth_login_attempts", "outbox", "inbox"},
            "copilot": {"brief_jobs", "knowledge_builds", "knowledge_chunks", "outbox", "inbox"},
        }
        if postgres:
            assert SCHEMAS <= set(inspect(connection).get_schema_names())
            for schema, tables in expected.items():
                assert set(inspect(connection).get_table_names(schema=schema)) == tables
            assert set(inspect(connection).get_table_names()) == {"alembic_version"}
            connection.execute(text("INSERT INTO copilot.knowledge_builds(index_id, metadata) VALUES ('test', '{}')"))
            connection.execute(text(
                "INSERT INTO copilot.knowledge_chunks "
                "(chunk_id,index_id,document_id,source,heading,content,embedding) "
                "VALUES ('chunk','test','doc','source','heading','review transaction', CAST(:vector AS vector))"
            ), {"vector": "[" + ",".join(["1"] * 768) + "]"})
            assert connection.scalar(text(
                "SELECT count(*) FROM copilot.knowledge_chunks WHERE search @@ to_tsquery('simple', 'review')"
            )) == 1
        # Repeat upgrade must preserve existing business records and versions.
        prefix = "ingestion." if postgres else ""
        connection.execute(text(f"INSERT INTO {prefix}transactions(id,data,version,created_at) "
                                "VALUES ('kept','{}',3,CURRENT_TIMESTAMP)"))
        command.upgrade(config, "head")
        assert connection.scalar(text(f"SELECT version FROM {prefix}transactions WHERE id='kept'")) == 3
        command.check(config)
        command.downgrade(config, "base")
        assert set(inspect(connection).get_table_names()) == {"alembic_version"}
        if postgres:
            assert not SCHEMAS & set(inspect(connection).get_schema_names())
        command.upgrade(config, "head")
        command.check(config)


def test_postgresql_offline_sql_creates_service_schemas_directly():
    output = io.StringIO()
    config = Config(str(ROOT / "alembic.ini"), output_buffer=output)
    config.set_main_option("sqlalchemy.url", "postgresql+psycopg://localhost/offline")
    command.upgrade(config, "head", sql=True)
    sql = output.getvalue()
    for schema in SCHEMAS:
        assert f"CREATE SCHEMA {schema}" in sql
        assert f"CREATE TABLE {schema}.outbox" in sql
    assert "CREATE TABLE cases.auth_users" in sql
    assert "embedding vector(768)" in sql
    assert "SET SCHEMA" not in sql
    assert "legacy_imports" not in sql


def test_compose_entrypoint_uses_alembic(tmp_path):
    url = f"sqlite:///{tmp_path / 'entrypoint.db'}"
    environment = {**os.environ, "DATABASE_URL": url, "PYTHONPATH": str(ROOT / "backend")}
    subprocess.run([sys.executable, str(ROOT / "deploy/migrate.py")], cwd=tmp_path,
                   env=environment, check=True, capture_output=True, text=True)
    engine = create_engine(url)
    try:
        with engine.connect() as connection:
            assert connection.scalar(text("SELECT version_num FROM alembic_version")) == "0005"
    finally:
        engine.dispose()


@pytest.mark.skipif(not POSTGRES_URL, reason="Requires transactional PostgreSQL DDL")
def test_failed_upgrade_rolls_back_schema_and_version(engine):
    with engine.begin() as connection:
        connection.execute(text("CREATE SCHEMA copilot"))
    with pytest.raises(SQLAlchemyError):
        with engine.begin() as connection:
            command.upgrade(config_for(connection), "head")
    with engine.connect() as connection:
        assert not {"ingestion", "scoring", "cases"} & set(inspect(connection).get_schema_names())
        assert not inspect(connection).get_table_names()


@pytest.mark.skipif(not POSTGRES_URL, reason="Requires PostgreSQL schema permissions")
def test_services_exchange_events_and_cannot_write_other_schemas(engine, monkeypatch):
    from app.cases.service import event_handler as case_handler
    from app.copilot import service as copilot
    from app.core.broker import consume_once
    from app.core.events import Event
    from app.ingestion.service import accept, project_result
    from app.scoring.service import handler
    from app.transactions.schemas import TransactionInput
    from sqlalchemy.orm import sessionmaker

    from deploy.prepare_databases import grant_runtime_access

    services = ["ingestion", "scoring", "cases", "copilot"]
    with engine.begin() as connection:
        command.upgrade(config_for(connection), "head")
        for service in services:
            role = f"ft_{service}"
            connection.execute(text(f"DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_roles "
                                    f"WHERE rolname='{role}') THEN CREATE ROLE {role}; END IF; END $$"))
        grant_runtime_access(connection.connection.driver_connection)
        for service in services:
            for other in services:
                allowed = connection.scalar(text(
                    "SELECT has_table_privilege(:role,:table,'INSERT')"
                ), {"role": f"ft_{service}", "table": f"{other}.outbox"})
                assert allowed == (service == other)

    def run(service, work):
        with engine.begin() as connection:
            connection.execute(text(f"SET LOCAL ROLE ft_{service}"))
            connection.execute(text(f"SET LOCAL search_path TO {service}, public"))
            factory = sessionmaker(connection, expire_on_commit=False)
            return work(factory)

    # Real role enforcement: the scoring role cannot touch cases.
    with pytest.raises(SQLAlchemyError, match="permission denied"):
        run("scoring", lambda f: f().execute(text("SELECT * FROM cases.cases")))

    payload = {"transaction_id": "event-boundary", "trans_date_trans_time": "2020-06-22T02:00:00",
               "amt": 950, "category": "shopping_net", "lat": 10, "long": 106,
               "merch_lat": 11, "merch_long": 107}
    run("ingestion", lambda f: accept(f, TransactionInput(**payload)))

    def outgoing(service):
        with engine.connect() as connection:
            return Event.model_validate(connection.scalar(text(
                f"SELECT event FROM {service}.outbox ORDER BY created_at DESC LIMIT 1")))

    class Model:
        thresholds = [0.2, 0.8]
        version = "test-model"
        routing_version = "test-routing"

        def predict(self, transaction):
            return 0.9, {"amt": 950}

    accepted = outgoing("ingestion")
    run("scoring", lambda f: consume_once(f, accepted, handler(Model())))
    completed = outgoing("scoring")
    assert completed.event_type == "scoring.completed"
    with engine.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM cases.cases")) == 0
        assert connection.scalar(text("SELECT data->>'processing' FROM ingestion.transactions")) == "accepted"
    run("ingestion", lambda f: consume_once(f, completed, project_result))
    run("cases", lambda f: consume_once(f, completed, case_handler))
    requested = outgoing("cases")
    assert requested.event_type == "brief.requested"
    docs = [{"chunk_id": "a", "document_id": "playbook", "source": "test.md",
             "heading": "Review", "content": "Review evidence"}]
    monkeypatch.setattr(copilot, "retrieve", lambda s, q: ("test-index", docs))
    brief = copilot.Brief(summary="Review required", observations=[
        {"text": "High risk", "evidence_paths": ["risk"]}], checklist=[
        {"action": "Check source", "chunk_ids": ["a"]},
        {"action": "Request verification", "chunk_ids": ["a"]}], limitations=["No history"])
    monkeypatch.setattr(copilot, "call", lambda *args: {"candidates": [{"finishReason": "STOP",
        "content": {"parts": [{"text": brief.model_dump_json()}]}}]})
    run("copilot", lambda f: consume_once(f, requested, copilot.event_handler))
    brief_event = outgoing("copilot")
    assert brief_event.event_type == "brief.completed"
    with engine.connect() as connection:
        assert connection.scalar(text("SELECT data->>'brief_status' FROM cases.cases")) == "pending"
    run("cases", lambda f: consume_once(f, brief_event, case_handler))
    run("cases", lambda f: consume_once(f, brief_event, case_handler))
    with engine.connect() as connection:
        assert connection.scalar(text("SELECT data->>'brief_status' FROM cases.cases")) == "completed"
        # Both consumers processed the same scoring event independently.
        for service in ["ingestion", "cases"]:
            assert connection.scalar(text(f"SELECT count(*) FROM {service}.inbox WHERE id=:id"),
                                     {"id": completed.event_id}) == 1
