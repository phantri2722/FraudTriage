"""Read-only verification of a runtime service's database boundary."""

from app.core.config import settings
from app.core.db import database
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError


def main() -> None:
    config = settings()
    engine, _ = database(config.database_url)
    try:
        with engine.connect() as connection:
            assert connection.scalar(text("SELECT current_schema()")) == config.service
            for schema in ["ingestion", "scoring", "cases", "copilot"]:
                accessible = connection.scalar(
                    text("SELECT has_schema_privilege(current_user,:schema,'USAGE')"),
                    {"schema": schema},
                )
                assert accessible == (schema == config.service), schema
            assert connection.scalar(
                text("SELECT has_table_privilege(current_user,:table,'INSERT')"),
                {"table": f"{config.service}.outbox"},
            )
        other = "cases" if config.service != "cases" else "scoring"
        try:
            with engine.connect() as connection:
                connection.execute(text(f"SELECT 1 FROM {other}.outbox LIMIT 0"))
        except DBAPIError as exc:
            assert getattr(exc.orig, "sqlstate", None) == "42501"
        else:
            raise AssertionError("Cross-service access was not denied")
        print(f"{config.service}: own schema writable; cross-service access denied")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
