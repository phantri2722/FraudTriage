#!/bin/sh
set -eu
# Owner passwords generated as hex by configure.py; use psql variable quoting regardless.
for owner in ingestion scoring cases copilot; do
  psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
    -v owner="$owner" -v password="$SERVICE_DB_PASSWORD" <<'SQL'
CREATE USER :"owner" PASSWORD :'password';
CREATE DATABASE :"owner" OWNER :"owner";
REVOKE CONNECT ON DATABASE :"owner" FROM PUBLIC;
GRANT CONNECT ON DATABASE :"owner" TO :"owner";
SQL
done
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname copilot \
  -c 'CREATE EXTENSION IF NOT EXISTS vector;'
