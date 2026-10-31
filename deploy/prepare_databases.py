"""Provision the application database and the four service roles."""

import os

import psycopg
from psycopg import sql


def main() -> None:
    common = {"host": "postgres", "user": "admin", "password": os.environ["POSTGRES_PASSWORD"]}
    with psycopg.connect(dbname="admin", autocommit=True, **common) as connection:
        if not connection.execute("SELECT 1 FROM pg_roles WHERE rolname='fraudtriage'").fetchone():
            connection.execute("CREATE ROLE fraudtriage LOGIN")
        connection.execute(
            sql.SQL("ALTER ROLE fraudtriage PASSWORD {}").format(
                sql.Literal(os.environ["APP_DB_PASSWORD"])
            )
        )
        if not connection.execute(
            "SELECT 1 FROM pg_database WHERE datname='fraudtriage'"
        ).fetchone():
            connection.execute("CREATE DATABASE fraudtriage OWNER fraudtriage")
        connection.execute("REVOKE CONNECT ON DATABASE fraudtriage FROM PUBLIC")
        connection.execute("GRANT CONNECT ON DATABASE fraudtriage TO fraudtriage")
        for service in ["ingestion", "scoring", "cases", "copilot"]:
            role = f"ft_{service}"
            if not connection.execute(
                "SELECT 1 FROM pg_roles WHERE rolname=%s", (role,)
            ).fetchone():
                connection.execute(sql.SQL("CREATE ROLE {} LOGIN").format(sql.Identifier(role)))
            connection.execute(
                sql.SQL("ALTER ROLE {} PASSWORD {}").format(
                    sql.Identifier(role), sql.Literal(os.environ[f"{service.upper()}_DB_PASSWORD"])
                )
            )
            connection.execute(
                sql.SQL("GRANT CONNECT ON DATABASE fraudtriage TO {}").format(sql.Identifier(role))
            )
            connection.execute(
                sql.SQL(
                    "ALTER ROLE {} IN DATABASE fraudtriage SET search_path TO {}, public"
                ).format(sql.Identifier(role), sql.Identifier(service))
            )
    with psycopg.connect(dbname="fraudtriage", autocommit=True, **common) as connection:
        connection.execute("CREATE EXTENSION IF NOT EXISTS vector")
    print("Application database is ready.")


if __name__ == "__main__":
    main()


def grant_runtime_access(connection: psycopg.Connection | None = None) -> None:
    if connection is None:
        common = {"host": "postgres", "user": "admin", "password": os.environ["POSTGRES_PASSWORD"]}
        with psycopg.connect(dbname="fraudtriage", autocommit=True, **common) as opened:
            grant_runtime_access(opened)
        return
    connection.execute("REVOKE ALL ON SCHEMA public FROM PUBLIC")
    connection.execute("REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC")
    connection.execute("GRANT USAGE ON SCHEMA public TO ft_copilot")
    # pgvector types/functions live in public; no public table privileges are granted.
    for service in ["ingestion", "scoring", "cases", "copilot"]:
        schema, role = sql.Identifier(service), sql.Identifier(f"ft_{service}")
        connection.execute(sql.SQL("REVOKE ALL ON SCHEMA {} FROM PUBLIC").format(schema))
        connection.execute(sql.SQL("GRANT USAGE ON SCHEMA {} TO {}").format(schema, role))
        connection.execute(
            sql.SQL(
                "GRANT SELECT,INSERT,UPDATE,DELETE ON ALL TABLES IN SCHEMA {} TO {}"
            ).format(schema, role)
        )
        connection.execute(
            sql.SQL("GRANT USAGE,SELECT ON ALL SEQUENCES IN SCHEMA {} TO {}").format(
                schema, role
            )
        )
