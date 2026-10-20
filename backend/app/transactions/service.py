"""Coordinate baseline inference and the saved alert threshold."""

import logging
import math

import pandas as pd
from ml.fraud_ml.predictor import BaselinePredictor

from app.transactions.schemas import TransactionRequest, TransactionResponse

logger = logging.getLogger(__name__)


class ScoringError(Exception):
    """The model could not produce a valid score."""


def score_transaction(
    transaction: TransactionRequest, predictor: BaselinePredictor
) -> TransactionResponse:
    try:
        inputs = pd.DataFrame([transaction.model_dump()])
        score = float(predictor.predict_scores(inputs)[0])
        if not math.isfinite(score) or not 0 <= score <= 1:
            raise ValueError("The model returned an invalid score.")
    except Exception as error:
        logger.exception("Transaction scoring failed.")
        raise ScoringError("The model could not score the transaction.") from error

    return TransactionResponse(
        trans_num=transaction.trans_num,
        fraud_score=score,
        threshold=predictor.threshold,
        predicted_fraud=score >= predictor.threshold,
    )
