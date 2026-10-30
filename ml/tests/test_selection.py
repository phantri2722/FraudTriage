import hashlib

import pytest
from fraud_ml.predictor import Predictor

from ml.train import candidate_models, select_model


def test_selection_does_not_use_test_metrics():
    candidates = {
        "hist_gradient_boosting": {"validation": {"pr_auc_average_precision": .8,
            "recall_at_top1pct": .6}, "test": {"pr_auc_average_precision": .1}},
        "catboost": {"validation": {"pr_auc_average_precision": .7,
            "recall_at_top1pct": .9}, "test": {"pr_auc_average_precision": 1}},
    }
    assert select_model(candidates) == "hist_gradient_boosting"
    candidates["catboost"]["test"]["pr_auc_average_precision"] = 0
    assert select_model(candidates) == "hist_gradient_boosting"


def test_checksum_is_verified_before_deserialization(tmp_path):
    artifact = tmp_path / "model.joblib"
    original = b"not a valid model but matching integrity record"
    artifact.write_bytes(original)
    (tmp_path / "model.joblib.sha256").write_text(hashlib.sha256(original).hexdigest())
    artifact.write_bytes(b"corrupted")
    with pytest.raises(ValueError, match="checksum mismatch"):
        Predictor(artifact, verify_checksum=True)


def test_native_categorical_models_use_only_baseline_category():
    candidates = candidate_models()
    assert candidates["catboost"].get_params()["cat_features"] == ["category"]
    assert candidates["catboost_balanced"].get_params()["allow_writing_files"] is False
