"""Periodic, supervised aggregation using only the Cases database role."""

import logging
import time

from app.core.config import settings
from app.core.db import database
from app.monitoring.service import refresh_reports


def main() -> None:
    config = settings()
    engine, factory = database(config.database_url)
    try:
        while True:
            try:
                refresh_reports(factory)
            except Exception:
                logging.exception("Monitoring aggregation failed; previous report retained")
            time.sleep(config.monitoring_interval_seconds)
    finally:
        engine.dispose()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
