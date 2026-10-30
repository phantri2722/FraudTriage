"""Verify an owner can read its own DB but cannot connect to another owner's DB."""

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError

from app.core.config import settings

own = make_url(settings().database_url)
with create_engine(own).connect() as connection:
    connection.exec_driver_sql("SELECT 1")
other = "scoring" if own.database != "scoring" else "ingestion"
try:
    with create_engine(own.set(database=other)).connect() as connection:
        connection.exec_driver_sql("SELECT 1")
except OperationalError:
    print("Owner database available; cross-owner database connection denied.")
else:
    raise AssertionError("Owner can connect to another owner's database")
