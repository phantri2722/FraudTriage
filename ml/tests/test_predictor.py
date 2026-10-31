import joblib
import numpy as np
import pytest
from fraud_ml.features import FEATURE_VERSION
from fraud_ml.predictor import Predictor


class FixedPipeline:
    def __init__(self, score):
        self.score = score

    def predict_proba(self, frame):
        assert list(frame.columns) == ["amt", "category", "trans_time"]
        assert frame.iloc[0].to_dict() == {
            "amt": 100, "category": "shopping_net", "trans_time": 12,
        }
        return np.array([[1 - self.score, self.score]])


@pytest.mark.parametrize("score", [0.19, 0.2, 0.8])
def test_model_inputs_and_score_snapshot(tmp_path, score):
    path = tmp_path / "model.joblib"
    joblib.dump({
        "pipeline": FixedPipeline(score),
        "feature_version": FEATURE_VERSION,
        "model_version": "baseline-test",
        "routing_version": "validation-test",
        "thresholds": [0.2, 0.8],
    }, path)
    result = Predictor(path).predict({
        "amt": 100, "category": "shopping_net", "trans_date_trans_time": "2020-06-22T12:00:00",
    })
    assert result[0] == score
    assert result[1] == {"amt": 100, "category": "shopping_net", "trans_time": 12}
