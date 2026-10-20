"""API startup, model lifecycle, and router registration."""

import math
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fraud_ml.predictor import BaselinePredictor

from app.transactions.router import router as transactions_router

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MODEL_PATH = Path(
    os.environ.get("FRAUDTRIAGE_MODEL_PATH", PROJECT_ROOT / "artifacts" / "baseline.joblib")
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load once. Missing or incompatible artifacts prevent startup.
    predictor = BaselinePredictor(MODEL_PATH)
    if not math.isfinite(predictor.threshold) or not 0 <= predictor.threshold <= 1:
        raise ValueError("The saved threshold must be a finite number between 0 and 1.")
    app.state.predictor = predictor
    try:
        yield
    finally:
        del app.state.predictor


app = FastAPI(title="FraudTriage", version="0.1.0", lifespan=lifespan)
app.include_router(transactions_router)


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    """Report process liveness; this does not check database or model readiness."""
    return {"status": "ok"}
