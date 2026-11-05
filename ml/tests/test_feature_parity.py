"""Check that extracting notebook code preserves baseline behavior."""

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest
from fraud_ml.features import LEGACY_FEATURES as FEATURES
from fraud_ml.features import prepare_features
from fraud_ml.pipeline import build_pipeline
from fraud_ml.predictor import BaselinePredictor
from threadpoolctl import threadpool_limits


def test_features_match_original_notebook():
    transactions = pd.DataFrame({
        "amt": [2.86, 1000.0, 15.0],
        "category": ["personal_care", "shopping_net", "__unseen_category_for_check__"],
        "trans_date_trans_time": [
            "2020-01-01 00:00:00", "2020-01-01 23:59:59", "2020-02-29 12:30:00",
        ],
        "is_fraud": [0, 1, 0],  # Labels and other columns must not become inputs.
    }, index=[7, 2, 9])
    expected = transactions.copy()
    expected["transaction_time"] = pd.to_datetime(expected["trans_date_trans_time"], errors="raise")
    expected["trans_time"] = expected["transaction_time"].dt.hour

    pd.testing.assert_frame_equal(prepare_features(transactions), expected[FEATURES])


def test_saved_baseline_scores_and_settings_are_unchanged():
    artifact_path = Path(__file__).resolve().parents[2] / "artifacts" / "baseline.joblib"
    if not artifact_path.is_file():
        pytest.skip("The local baseline artifact is needed for prediction parity.")

    saved = joblib.load(artifact_path)
    predictor = BaselinePredictor(artifact_path)
    transactions = pd.DataFrame({
        "amt": [2.86, 1000.0, 15.0],
        "category": ["personal_care", "shopping_net", "__unseen_category_for_check__"],
        "trans_date_trans_time": [
            "2020-01-01 00:00:00", "2020-01-01 23:59:59", "2020-02-29 12:30:00",
        ],
    })
    original_inputs = transactions[["amt", "category"]].copy()
    original_inputs["trans_time"] = pd.to_datetime(transactions["trans_date_trans_time"]).dt.hour
    with threadpool_limits(limits=1):
        expected_scores = saved["model"].predict_proba(original_inputs)[:, 1]

    np.testing.assert_array_equal(predictor.predict_scores(transactions), expected_scores)
    assert predictor.threshold == saved["threshold"] == 0.3
    # Parameter representations include nested encoder/model settings, not fitted state.
    assert repr(build_pipeline().get_params()) == repr(saved["model"].get_params())
