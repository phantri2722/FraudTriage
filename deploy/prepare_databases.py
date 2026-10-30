"""Provision owner databases/credentials for new and existing volumes without removing data."""

import os

import psycopg
from psycopg import sql


def main():
    common = {"host": "postgres", "user": "admin", "password": os.environ["POSTGRES_PASSWORD"]}
    with psycopg.connect(dbname="admin", autocommit=True, **common) as connection:
        for owner in ["ingestion", "scoring", "cases", "copilot"]:
            password = os.environ[f"{owner.upper()}_DB_PASSWORD"]
            if not connection.execute("SELECT 1 FROM pg_roles WHERE rolname=%s", (owner,)).fetchone():
                connection.execute(sql.SQL("CREATE ROLE {} LOGIN").format(sql.Identifier(owner)))
            connection.execute(sql.SQL("ALTER ROLE {} PASSWORD {}").format(
                sql.Identifier(owner), sql.Literal(password)))
            if not connection.execute("SELECT 1 FROM pg_database WHERE datname=%s", (owner,)).fetchone():
                connection.execute(sql.SQL("CREATE DATABASE {} OWNER {}").format(
                    sql.Identifier(owner), sql.Identifier(owner)))
            connection.execute(sql.SQL("REVOKE CONNECT ON DATABASE {} FROM PUBLIC").format(sql.Identifier(owner)))
            connection.execute(sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(
                sql.Identifier(owner), sql.Identifier(owner)))
    with psycopg.connect(dbname="copilot", autocommit=True, **common) as connection:
        connection.execute("CREATE EXTENSION IF NOT EXISTS vector")
    print("Owner databases and distinct role credentials are ready.")


if __name__ == "__main__":
    main()
