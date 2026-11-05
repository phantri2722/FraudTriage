"""Configuration and integrity checks for the single-model training pipeline."""

import hashlib

import pytest
from fraud_ml.features import CATEGORICAL
from fraud_ml.pipeline import build_model
from fraud_ml.predictor import Predictor

from ml.train import arguments


def test_training_defaults_to_full_data_cpu(monkeypatch):
    monkeypatch.setattr("sys.argv", ["train.py"])
    args = arguments()
    assert args.train_rows is None and args.test_rows is None
    assert (args.task_type, args.threads, args.iterations) == ("CPU", 4, 600)


def test_checksum_is_verified_before_deserialization(tmp_path):
    artifact = tmp_path / "model.joblib"
    original = b"not a valid model but matching integrity record"
    artifact.write_bytes(original)
    (tmp_path / "model.joblib.sha256").write_text(hashlib.sha256(original).hexdigest())
    artifact.write_bytes(b"corrupted")
    with pytest.raises(ValueError, match="checksum mismatch"):
        Predictor(artifact, verify_checksum=True)


def test_single_model_uses_context_categories_and_fixed_defaults():
    params = build_model().get_params()
    assert params["cat_features"] == CATEGORICAL
    assert params["iterations"] == 600 and params["depth"] == 10
    assert params["allow_writing_files"] is False
    assert params["task_type"] == "CPU" and params["thread_count"] == 4


def test_gpu_and_smoke_iterations_are_explicit_overrides(monkeypatch):
    monkeypatch.setattr("sys.argv", ["train.py", "--task-type", "GPU", "--threads", "2",
                                     "--iterations", "3", "--train-rows", "100"])
    args = arguments()
    params = build_model(args.task_type, args.threads, args.iterations).get_params()
    assert params["task_type"] == "GPU" and params["iterations"] == 3
    assert params["thread_count"] == 2 and args.train_rows == 100
