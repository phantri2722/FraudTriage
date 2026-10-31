"""Background processes: python -m app.worker {publisher,ingestion,scoring,cases,copilot}."""

import logging
import sys

from fraud_ml.predictor import Predictor

from app.core.broker import run_consumer, run_publisher
from app.core.config import settings
from app.core.db import database
from app.scoring.service import failed, handler, route


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    config = settings()
    _, factory = database(config.database_url)
    role = sys.argv[1]
    if role == "publisher":
        run_publisher(factory)
    elif role == "ingestion":
        from app.ingestion.service import project_result
        run_consumer(factory, "ingestion", project_result)
    elif role == "cases":
        from app.cases.service import event_handler
        run_consumer(factory, "cases", event_handler)
    elif role == "scoring":
        # Fail startup rather than accepting work with a broken artifact.
        predictor = Predictor(config.model_path, verify_checksum=True)
        route(0, predictor.thresholds)
        run_consumer(factory, "scoring", handler(predictor), failed)
    elif role == "copilot":
        from app.copilot.service import event_handler
        from app.copilot.service import failed as brief_failed
        run_consumer(factory, "copilot", event_handler, brief_failed)
    else:
        raise SystemExit(f"Unsupported role: {role}")


if __name__ == "__main__":
    main()
