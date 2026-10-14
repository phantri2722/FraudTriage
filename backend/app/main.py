"""API entry point; business modules will be registered here."""

from fastapi import FastAPI

app = FastAPI(title="FraudTriage", version="0.1.0")


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    """Report process liveness; this does not check database or model readiness."""
    return {"status": "ok"}
