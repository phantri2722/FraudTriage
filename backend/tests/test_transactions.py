"""Check the transaction API against the saved baseline and its error contract."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from app import main
from fastapi.testclient import TestClient
from threadpoolctl import threadpool_limits

TRANSACTION = {
    "trans_num": "demo-001",
    "trans_date_trans_time": "2020-06-21 23:30:00",
    "amt": 1000.0,
    "category": "shopping_net",
}


@pytest.fixture(scope="module")
def client():
    if not main.MODEL_PATH.is_file():
        pytest.skip("The local baseline artifact is needed for API inference tests.")
    with TestClient(main.app) as client:
        yield client


def test_api_matches_saved_model(client):
    predictor = main.app.state.predictor
    for category in ["shopping_net", "grocery_pos", "__unseen_category_for_check__"]:
        transaction = {**TRANSACTION, "category": category}
        # This is the original notebook's input format, including hour 23.
        inputs = pd.DataFrame([{"amt": 1000.0, "category": category, "trans_time": 23}])
        with threadpool_limits(limits=1):
            expected_score = predictor.model.predict_proba(inputs)[0, 1]

        response = client.post("/transactions/score", json=transaction)
        assert response.status_code == 200
        assert response.json() == {
            "trans_num": "demo-001",
            "status": "scored",
            "fraud_score": expected_score,
            "threshold": 0.3,
            "predicted_fraud": bool(expected_score >= 0.3),
        }
        assert main.app.state.predictor is predictor
    assert client.get("/health").json() == {"status": "ok"}


@pytest.mark.parametrize("changes", [
    {"is_fraud": 1},
    {"unix_time": 123},
    {"amt": -1},
    {"amt": True},
    {"trans_num": ""},
    {"category": "  "},
    {"trans_date_trans_time": "not a date"},
    {"trans_date_trans_time": "2020-06-21T23:30:00Z"},
])
def test_invalid_inputs_are_rejected(client, changes):
    response = client.post("/transactions/score", json={**TRANSACTION, **changes})
    assert response.status_code == 422
    assert "fraud_score" not in response.json()


def test_saved_threshold_is_inclusive(client, monkeypatch):
    predictor = main.app.state.predictor
    for score in [0.2999, 0.3]:
        monkeypatch.setattr(predictor, "predict_scores", lambda inputs: np.array([score]))
        result = client.post("/transactions/score", json=TRANSACTION).json()
        assert result["predicted_fraud"] is (score >= 0.3)


def test_inference_failure_returns_unscored(client, monkeypatch):
    def fail(inputs):
        raise RuntimeError("Test inference failure")

    monkeypatch.setattr(main.app.state.predictor, "predict_scores", fail)
    response = client.post("/transactions/score", json=TRANSACTION)
    assert response.status_code == 503
    assert response.json()["detail"]["status"] == "unscored"
    assert "fraud_score" not in response.json()["detail"]


def test_nonfinite_model_score_returns_unscored(client, monkeypatch):
    monkeypatch.setattr(
        main.app.state.predictor, "predict_scores", lambda inputs: np.array([np.nan])
    )
    response = client.post("/transactions/score", json=TRANSACTION)
    assert response.status_code == 503
    assert response.json()["detail"]["status"] == "unscored"


def test_missing_artifact_prevents_startup(monkeypatch):
    monkeypatch.setattr(main, "MODEL_PATH", Path("__missing_model_for_test.joblib"))
    with pytest.raises(FileNotFoundError), TestClient(main.app):
        pass
