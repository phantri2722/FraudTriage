"""HTTP endpoints for transaction scoring."""

from fastapi import APIRouter, HTTPException, Request

from app.transactions.schemas import TransactionRequest, TransactionResponse
from app.transactions.service import ScoringError, score_transaction

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.post("/score", response_model=TransactionResponse)
def score(transaction: TransactionRequest, request: Request) -> TransactionResponse:
    """Return a prediction without storing the transaction."""
    try:
        return score_transaction(transaction, request.app.state.predictor)
    except ScoringError as error:
        raise HTTPException(
            status_code=503,
            detail={
                "trans_num": transaction.trans_num,
                "status": "unscored",
                "message": "Model scoring failed. Try again later.",
            },
        ) from error
