"""Stateless local ML scoring demo, without database or LLM calls."""

import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fraud_ml.predictor import Predictor

from app.transactions.router import router as transactions_router

logger = logging.getLogger(__name__)
REPO_ROOT = Path(__file__).resolve().parents[2]


def create_app(artifact_path=None):
    @asynccontextmanager
    async def lifespan(app):
        model_path = Path(artifact_path or os.getenv("MODEL_PATH", "artifacts/model.joblib"))
        if not model_path.is_absolute():
            model_path = REPO_ROOT / model_path
        app.state.model_error = None
        try:
            app.state.predictor = Predictor(model_path)
            logger.info("Loaded model %s from %s", app.state.predictor.version, model_path)
        except Exception as exc:
            app.state.predictor = None
            app.state.model_error = type(exc).__name__
            logger.exception("Cannot load model from %s; scoring will return unscored", model_path)
        yield

    app = FastAPI(title="FraudTriage ML demo", version="0.3.0", lifespan=lifespan)
    app.include_router(transactions_router)

    @app.get("/health", tags=["health"])
    def health():
        return {"status": "ok"}

    @app.get("/ready", tags=["health"])
    def ready():
        model_ok = app.state.predictor is not None
        content = {"model": model_ok}
        if not model_ok:
            content.update(
                error=app.state.model_error or "MODEL_UNAVAILABLE",
                hint="Run training and start the API in the same uv environment; restart after training.",
            )
        return JSONResponse(status_code=200 if model_ok else 503, content=content)

    return app


app = create_app()
