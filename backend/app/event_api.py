"""Owner APIs: deployed separately using SERVICE and DATABASE_URL."""

from contextlib import asynccontextmanager

import httpx
from fastapi import Depends, FastAPI, HTTPException, Response
from sqlalchemy import func, select, text
from sqlalchemy.exc import SQLAlchemyError

from app.auth.dependencies import principal, require
from app.core.config import settings
from app.core.db import Outbox, Record, database, now
from app.ingestion.service import accept
from app.transactions.schemas import TransactionInput


def create_app(config=None, factory=None):
    config = config or settings()
    engine, sessions = database(config.database_url) if factory is None else (None, factory)

    @asynccontextmanager
    async def lifespan(app):
        yield
        if engine:
            engine.dispose()

    app = FastAPI(title=f"FraudTriage {config.service}", lifespan=lifespan)
    app.state.factory = sessions
    app.state.config = config

    @app.get("/me")
    def identity(user=Depends(principal)):
        return {"name": user.name, "role": user.role}

    @app.exception_handler(SQLAlchemyError)
    async def storage_unavailable(request, exc):
        from fastapi.responses import JSONResponse
        return JSONResponse(status_code=503, content={"detail": "Storage unavailable; retry safely"},
                            headers={"Retry-After": "5"})

    @app.get("/health")
    def health():
        return {"status": "ok", "service": config.service}

    @app.get("/ready")
    def ready():
        with sessions() as session:
            session.execute(text("SELECT 1"))
            backlog = session.scalar(select(func.count()).select_from(Outbox)
                                     .where(Outbox.published_at.is_(None)))
            if backlog >= config.max_backlog:
                raise HTTPException(503, "Outbox backlog limit reached")
            if config.service == "ingestion":
                pending = session.scalar(select(func.count()).select_from(Record).where(
                    Record.data["processing"].as_string() == "accepted"))
                if pending >= config.max_backlog:
                    raise HTTPException(503, "Scoring backlog limit reached")
        return {"status": "ready", "service": config.service, "outbox_pending": backlog}

    @app.get("/metrics")
    def metrics(user=Depends(principal)):
        require(user, "internal", "lead")
        with sessions() as session:
            pending = session.scalar(select(func.count()).select_from(Outbox)
                                     .where(Outbox.published_at.is_(None)))
            records = session.scalar(select(func.count()).select_from(Record))
            oldest = session.scalar(select(func.min(Outbox.created_at))
                                    .where(Outbox.published_at.is_(None)))
            if oldest and oldest.tzinfo is None:
                oldest = oldest.replace(tzinfo=now().tzinfo)
            age = (now() - oldest).total_seconds() if oldest else 0
        return Response(f'fraud_outbox_pending{{service="{config.service}"}} {pending}\n'
                        f'fraud_records{{service="{config.service}"}} {records}\n'
                        f'fraud_outbox_oldest_seconds{{service="{config.service}"}} {age}\n',
                        media_type="text/plain; version=0.0.4")

    if config.service == "ingestion":
        @app.post("/transactions", status_code=202)
        def submit(transaction: TransactionInput, response: Response, user=Depends(principal)):
            require(user, "ingest", "lead")
            data = accept(sessions, transaction)
            response.headers["Location"] = data["status_url"]
            return {k: v for k, v in data.items() if k not in {"fingerprint", "transaction"}}

        @app.get("/transactions/{transaction_id}")
        def status(transaction_id: str, user=Depends(principal)):
            require(user, "ingest", "analyst", "lead")
            with sessions() as session:
                record = session.get(Record, transaction_id)
                if not record:
                    raise HTTPException(404, "Transaction not found")
                accepted = {k: v for k, v in record.data.items() if k != "fingerprint"}
            if accepted["processing"] in {"scored", "unscored", "invalid"}:
                return accepted
            try:
                result = httpx.get(f"{config.scoring_url}/results/{transaction_id}",
                                   headers={"Authorization": "Bearer " +
                                            config.internal_api_key.get_secret_value()}, timeout=3)
                if result.status_code == 200:
                    return {**accepted, **result.json()}
                if result.status_code != 404:
                    raise HTTPException(503, "Scoring owner unavailable", headers={"Retry-After": "2"})
            except httpx.RequestError:
                raise HTTPException(503, "Scoring owner unavailable", headers={"Retry-After": "2"})
            return accepted

    if config.service == "scoring":
        @app.get("/results/{transaction_id}")
        def result(transaction_id: str, user=Depends(principal)):
            require(user, "internal")
            with sessions() as session:
                record = session.get(Record, transaction_id)
                if not record:
                    raise HTTPException(404, "Scoring pending")
                return record.data

    if config.service == "cases":
        from app.cases.router import router
        app.include_router(router)
        from app.auth.router import router as auth_router
        app.include_router(auth_router)

    return app


app = create_app()
