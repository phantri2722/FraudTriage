"""Real PostgreSQL runtime grants and concurrent feedback retries."""

import os
from concurrent.futures import ThreadPoolExecutor

import pytest
from alembic import command
from app.auth.dependencies import Principal
from app.cases.service import event_handler
from app.core.broker import consume_once
from app.monitoring.models import Feedback, Prediction
from app.monitoring.service import FeedbackInput, submit_feedback
from sqlalchemy import create_engine, func, select, text
from sqlalchemy.orm import sessionmaker
from test_migrations import config_for
from test_migrations import engine as engine
from test_monitoring import brief, score

from deploy.prepare_databases import grant_runtime_access

pytestmark = pytest.mark.skipif(not os.getenv("TEST_MIGRATION_DATABASE_URL"),
                                reason="Requires isolated PostgreSQL test database")


def test_runtime_role_projects_snapshots_and_concurrent_feedback_is_once(engine):
    with engine.begin() as connection:
        command.upgrade(config_for(connection), "head")
        for name in ("ingestion", "scoring", "cases", "copilot"):
            connection.execute(text(f"DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_roles "
                                    f"WHERE rolname='ft_{name}') THEN CREATE ROLE ft_{name}; "
                                    "END IF; END $$"))
        grant_runtime_access(connection.connection.driver_connection)
    runtime = create_engine(engine.url, connect_args={
        "options": "-crole=ft_cases -csearch_path=cases,public -clock_timeout=5000"})
    factory = sessionmaker(runtime, expire_on_commit=False)
    try:
        event = score(factory)
        consume_once(factory, event, event_handler)
        brief(factory)
        body = FeedbackInput(request_id="concurrent-feedback", brief_job_id="job-1", target="brief",
                             helpful=True)

        def submit(_):
            with factory.begin() as session:
                return submit_feedback(session, "high", body, Principal("alice", "analyst"))["id"]

        with ThreadPoolExecutor(max_workers=2) as pool:
            identities = list(pool.map(submit, range(2)))
        assert identities[0] == identities[1]
        with factory() as session:
            assert session.scalar(select(func.count()).select_from(Prediction)) == 1
            assert session.scalar(select(func.count()).select_from(Feedback)) == 1
            assert session.scalar(text("SELECT current_user")) == "ft_cases"
            assert session.scalar(text(
                "SELECT has_schema_privilege(current_user,'scoring','USAGE')")) is False
    finally:
        runtime.dispose()
