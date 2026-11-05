"""A fitted artifact gives the same scores in batch and after online restarts."""

import hashlib
import json

import joblib
import numpy as np
import pandas as pd
from fraud_ml.features import FEATURE_VERSION, FEATURES, features, update_history
from fraud_ml.pipeline import build_model
from fraud_ml.predictor import Predictor


def test_fitted_catboost_batch_online_and_reload_parity(tmp_path):
    rows = pd.DataFrame([{
        "transaction_id": f"tx-{i:03}", "trans_date_trans_time": f"2020-06-22T{i:02}:00:00",
        "account_token": "account-test", "merchant_token": f"shop-{i % 3}",
        "city_token": "city-test", "gender": "F", "state": "CA", "job": "Engineer",
        "dob": "1980-01-01", "city_pop": 1000, "amt": 100. + i * 20,
        "category": "shopping_net" if i % 2 else "food_dining", "lat": 10., "long": 106.,
        "merch_lat": 11., "merch_long": 107.,
    } for i in range(12)])
    frame = features(rows)
    model = build_model(thread_count=1, iterations=3)
    model.fit(frame, np.arange(len(rows)) % 2, verbose=False)
    expected = model.predict_proba(frame, thread_count=1)[:, 1]
    path = tmp_path / "model.joblib"
    joblib.dump({
        "pipeline": model, "feature_version": FEATURE_VERSION,
        "model_version": "catboost-test", "routing_version": "routing-test",
        "thresholds": [.2, .8], "predict_kwargs": {"thread_count": 1},
    }, path)
    path.with_suffix(".joblib.sha256").write_text(hashlib.sha256(path.read_bytes()).hexdigest())
    history, actual = None, []
    for row in rows.to_dict("records"):
        # Simulate process restart and DB serialization between each transaction.
        predictor = Predictor(path, verify_checksum=True)
        score, snapshot = predictor.predict(row, json.loads(json.dumps(history)))
        actual.append(score)
        assert set(snapshot) == set(FEATURES)
        history = update_history(history, row)
    np.testing.assert_allclose(actual, expected, rtol=0, atol=1e-12)
