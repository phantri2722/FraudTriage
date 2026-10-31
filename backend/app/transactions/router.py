"""Transaction admission and status, served by the shared API."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from app.auth.dependencies import Principal, principal, require
from app.ingestion.models import Transaction
from app.ingestion.service import accept
from app.transactions.schemas import TransactionInput

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.post("", status_code=202)
def submit(
    transaction: TransactionInput,
    request: Request,
    response: Response,
    user: Principal = Depends(principal),
) -> dict[str, Any]:
    require(user, "ingest", "lead")
    data = accept(request.app.state.factory, transaction)
    response.headers["Location"] = data["status_url"]
    return {k: v for k, v in data.items() if k not in {"fingerprint", "transaction"}}


@router.get("/{transaction_id}")
def status(
    transaction_id: str, request: Request, user: Principal = Depends(principal)
) -> dict[str, Any]:
    require(user, "ingest", "analyst", "lead")
    with request.app.state.factory() as session:
        record = session.get(Transaction, transaction_id)
        if record is None:
            raise HTTPException(404, "Transaction not found")
        return {k: v for k, v in record.data.items() if k != "fingerprint"}
