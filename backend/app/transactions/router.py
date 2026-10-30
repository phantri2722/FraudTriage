from fastapi import APIRouter, Request

from app.transactions import service
from app.transactions.schemas import TransactionInput

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.post("")
def submit(transaction: TransactionInput, request: Request):
    return service.process(request.app.state.predictor, transaction)
