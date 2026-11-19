"""Shared API factory; each service exposes only its own routes."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from sqlalchemy import func, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.auth.dependencies import Principal, principal, require
from app.auth.router import router as auth_router
from app.cases.models import Case
from app.cases.router import router as cases_router
from app.core.config import Settings, settings
from app.core.db import Outbox, database, now
from app.ingestion.models import Transaction
from app.monitoring.router import router as monitoring_router
from app.monitoring.service import metrics_text
from app.transactions.router import router as transactions_router


def create_app(
    config: Settings | None = None, factory: sessionmaker[Session] | None = None
) -> FastAPI:
    config = config or settings()
    engine, sessions = database(config.database_url) if factory is None else (None, factory)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        yield
        if engine:
            engine.dispose()

    if config.service not in {"ingestion", "cases"}:
        raise ValueError("Only ingestion and cases expose HTTP APIs")
    app = FastAPI(title=f"FraudTriage {config.service}", lifespan=lifespan)
    app.state.config = config
    app.state.factory = sessions

    if config.service == "ingestion":
        app.include_router(transactions_router)
    else:
        app.include_router(cases_router)
        app.include_router(auth_router)
        app.include_router(monitoring_router)

    @app.exception_handler(SQLAlchemyError)
    async def storage_unavailable(request: Request, exc: SQLAlchemyError) -> JSONResponse:
        return JSONResponse(
            status_code=503,
            content={"detail": "Storage unavailable; retry safely"},
            headers={"Retry-After": "5"},
        )

    @app.get("/me", tags=["authentication"])
    def identity(user: Principal = Depends(principal)) -> dict[str, str]:
        return {"name": user.name, "role": user.role}

    @app.get("/health", tags=["health"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/ready", tags=["health"])
    def ready() -> dict[str, Any]:
        with sessions() as session:
            session.execute(text("SELECT 1"))
            pending = session.scalar(
                select(func.count()).select_from(Outbox).where(Outbox.published_at.is_(None))
            )
            accepted = 0
            if config.service == "ingestion":
                accepted = session.scalar(
                    select(func.count())
                    .select_from(Transaction)
                    .where(Transaction.data["processing"].as_string() == "accepted")
                )

        if pending >= config.max_backlog or accepted >= config.max_backlog:
            raise HTTPException(503, "Processing backlog limit reached")
        return {"status": "ready", "outbox_pending": pending, "transactions_pending": accepted}

    @app.get("/metrics", tags=["health"])
    def metrics(user: Principal = Depends(principal)) -> Response:
        require(user, "internal", "lead")
        with sessions() as session:
            pending = session.scalar(
                select(func.count()).select_from(Outbox).where(Outbox.published_at.is_(None))
            )
            records = session.scalar(
                select(func.count()).select_from(
                    Transaction if config.service == "ingestion" else Case
                )
            )
            oldest = session.scalar(
                select(func.min(Outbox.created_at)).where(Outbox.published_at.is_(None))
            )
            if oldest and oldest.tzinfo is None:
                oldest = oldest.replace(tzinfo=now().tzinfo)
            age = (now() - oldest).total_seconds() if oldest else 0
            quality_metrics = metrics_text(session) if config.service == "cases" else ""
        return Response(
            f"fraud_outbox_pending {pending}\nfraud_records {records}\n"
            f"fraud_outbox_oldest_seconds {age}\n" + quality_metrics,
            media_type="text/plain; version=0.0.4",
        )

    return app


app = create_app()
