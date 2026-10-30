"""Score one request without keeping transactions or results."""

import logging

logger = logging.getLogger(__name__)


def process(predictor, transaction):
    result = {
        "id": transaction.transaction_id,
        "processing": "unscored",
        "score": None,
        "risk": None,
        "features": None,
        "model_version": getattr(predictor, "version", None),
        "routing_version": getattr(predictor, "routing_version", None),
        "review_required": True,
        "error": None,
    }
    try:
        if predictor is None:
            result["error"] = "ML_UNAVAILABLE: manual review required"
            return result
        score, risk, snapshot = predictor.score(transaction.model_dump(mode="json"))
        result.update(
            processing="scored",
            score=score,
            risk=risk,
            features=snapshot,
            review_required=risk in {"medium", "high"},
        )
    except Exception:
        logger.exception("ML inference failed; returning unscored")
        result["error"] = "ML_UNAVAILABLE: manual review required"
    return result
