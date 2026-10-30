import pytest
from app.main import create_app
from fastapi.testclient import TestClient

PAYLOAD = {
    "transaction_id": "tx-1",
    "trans_date_trans_time": "2020-06-22T12:00:00",
    "amt": 100.0,
    "category": "shopping_net",
    "lat": 10,
    "long": 106,
    "merch_lat": 11,
    "merch_long": 107,
}


class Predictor:
    version = "test-model"
    routing_version = "test-routing"

    def __init__(self, risk):
        self.risk = risk
        self.calls = 0

    def score(self, payload):
        self.calls += 1
        return 0.8, self.risk, {"log_amount": 4.615}


@pytest.fixture
def client():
    with TestClient(create_app(artifact_path="artifacts/missing-test-model.joblib")) as client:
        yield client


@pytest.mark.parametrize("risk,review", [("low", False), ("medium", True), ("high", True)])
def test_routing(client, risk, review):
    client.app.state.predictor = Predictor(risk)
    response = client.post("/transactions", json=PAYLOAD)
    assert response.status_code == 200
    result = response.json()
    assert result["risk"] == risk and result["processing"] == "scored"
    assert result["review_required"] is review
    assert result["model_version"] == "test-model"


def test_requests_are_scored_independently(client):
    predictor = Predictor("low")
    client.app.state.predictor = predictor
    for amount in [100, 100, 101]:
        assert client.post("/transactions", json={**PAYLOAD, "amt": amount}).status_code == 200
    assert predictor.calls == 3
    client.app.state.predictor = None
    assert client.post("/transactions", json=PAYLOAD).json()["processing"] == "unscored"
    assert not hasattr(client.app.state, "engine")


def test_missing_model_fallback(client):
    assert client.get("/ready").status_code == 503
    assert client.get("/ready").json()["error"] == "FileNotFoundError"
    result = client.post("/transactions", json=PAYLOAD).json()
    assert result["processing"] == "unscored"
    assert result["score"] is None and result["risk"] is None
    assert result["review_required"] is True


def test_inference_failure(client):
    class BrokenPredictor(Predictor):
        def score(self, payload):
            raise TimeoutError("Injected failure")

    client.app.state.predictor = BrokenPredictor("high")
    result = client.post("/transactions", json=PAYLOAD).json()
    assert result["processing"] == "unscored" and result["risk"] is None
    assert result["error"] == "ML_UNAVAILABLE: manual review required"


@pytest.mark.parametrize(
    "changes",
    [
        {"is_fraud": 1},
        {"amt": -1},
        {"lat": 91},
        {"category": " "},
        {"trans_date_trans_time": "invalid"},
    ],
)
def test_invalid_input_never_reaches_model(client, changes):
    predictor = Predictor("low")
    client.app.state.predictor = predictor
    assert client.post("/transactions", json={**PAYLOAD, **changes}).status_code == 422
    assert predictor.calls == 0


def test_model_path_is_independent_of_working_directory(monkeypatch):
    from app import main

    paths = []

    def load(path):
        paths.append(path)
        return Predictor("low")

    monkeypatch.setattr(main, "Predictor", load)
    with TestClient(main.create_app(artifact_path="artifacts/model.joblib")) as client:
        assert client.get("/ready").json() == {"model": True}
    assert paths == [main.REPO_ROOT / "artifacts/model.joblib"]
