"""Training protocol, artifact-version evaluation, and historical report preservation."""

import hashlib
import json
from argparse import Namespace
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest
from fraud_ml.features import LEGACY_FEATURES, LEGACY_VERSION
from fraud_ml.lightgbm_features import (
    FEATURE_VERSION as LIGHTGBM_FEATURE_VERSION,
)
from fraud_ml.lightgbm_features import (
    FEATURES as LIGHTGBM_FEATURES,
)
from fraud_ml.metrics import metrics
from fraud_ml.predictor import Predictor
from fraud_ml.thresholds import quota_threshold

from deploy import ml_job
from ml import evaluate, train
from scripts.write_ml_summary import END, START, render_current, update_document


def csv_rows(count, start, prefix):
    return pd.DataFrame([{
        "trans_num": f"{prefix}-{i:04}", "trans_date_trans_time": timestamp,
        "amt": 10. + i * 7, "category": "shopping_net" if i % 2 else "food_dining",
        "lat": 10., "long": 106., "merch_lat": 11., "merch_long": 107.,
        "cc_num": "1234567890123456", "merchant": f"shop-{i % 3}", "city": "city-one",
        "gender": "F", "state": "CA", "job": "Engineer", "dob": "1980-01-01",
        "city_pop": 1000, "is_fraud": i % 2,
    } for i, timestamp in enumerate(pd.date_range(start, periods=count, freq="h"))])


@pytest.fixture
def training_args(tmp_path):
    source, test = tmp_path / "train.csv", tmp_path / "test.csv"
    rows = csv_rows(40, "2020-01-01", "source")
    rows.loc[31, "trans_date_trans_time"] = rows.loc[32, "trans_date_trans_time"]
    rows.to_csv(source, index=False)
    csv_rows(10, "2020-06-01", "test").to_csv(test, index=False)
    return Namespace(train_csv=str(source), test_csv=str(test), train_rows=None, test_rows=None,
                     threads=1, iterations=2, skip_test_report=False,
                     artifact=str(tmp_path / "model.joblib"), report=str(tmp_path / "report.json"))


def test_training_validation_thresholds_and_artifact(training_args):
    report = train.train(training_args)
    assert report["model"] == "lightgbm"
    assert not {"models", "candidates", "selected_model"} & report.keys()
    assert report["splits"]["train"]["end"] < report["splits"]["validation"]["start"]
    predictor = Predictor(training_args.artifact, verify_checksum=True)
    source = pd.read_csv(training_args.train_csv, parse_dates=["trans_date_trans_time", "dob"])
    validation_start = pd.Timestamp(report["splits"]["validation"]["start"])
    validation = source[source.trans_date_trans_time >= validation_start]
    scores = predictor.artifact["pipeline"].predict_proba(predictor.transform(validation))[:, 1]
    np.testing.assert_allclose(report["thresholds"],
                               [quota_threshold(scores, .04), quota_threshold(scores, .005)])
    assert predictor.thresholds == report["thresholds"]
    assert predictor.artifact["predict_kwargs"] == {}
    assert report["test"]["rows"] == 10
    assert train.metrics is metrics
    section = render_current(report)
    assert "LightGBM test" in section
    assert "PR-AUC (trapezoidal) | AP" in section
    assert "pr_auc" in report["test"] and "average_precision" in report["test"]
    assert "Trapezoidal" in report["metric_definitions"]["pr_auc"]


@pytest.mark.parametrize("failure", ["time", "ids", "labels"])
def test_training_rejects_leakage_before_features(training_args, monkeypatch, failure):
    path = training_args.train_csv if failure == "labels" else training_args.test_csv
    rows = pd.read_csv(path)
    if failure == "time":
        rows["trans_date_trans_time"] = "2019-01-01"
    elif failure == "ids":
        rows.loc[0, "trans_num"] = "source-0000"
    else:
        rows["is_fraud"] = 0
    rows.to_csv(path, index=False)

    def unexpected(_):
        pytest.fail("Feature construction must follow leakage and class validation")

    monkeypatch.setattr(train, "prepare", unexpected)
    with pytest.raises(ValueError, match={"time": "precede", "ids": "overlap",
                                         "labels": "both classes"}[failure]):
        train.train(training_args)


def test_skip_test_does_not_build_test_features(training_args, monkeypatch):
    training_args.skip_test_report = True
    original = train.prepare

    def source_only(rows):
        assert rows.trans_num.str.startswith("source-").all()
        return original(rows)

    monkeypatch.setattr(train, "prepare", source_only)
    report = train.train(training_args)
    assert "test" not in report and "rule_amount_baseline" not in report
    assert report["splits"]["test"]["rows"] == 10
    assert "Test measurement pending" in render_current(report)


class ContractModel:
    def __init__(self, columns):
        self.columns = columns

    def predict_proba(self, frame, **kwargs):
        assert list(frame.columns) == self.columns
        scores = np.linspace(.01, .99, len(frame))
        return np.column_stack([1 - scores, scores])


@pytest.mark.parametrize("version,columns", [(LEGACY_VERSION, LEGACY_FEATURES),
                                           (LIGHTGBM_FEATURE_VERSION, LIGHTGBM_FEATURES)])
def test_evaluation_transform_and_full_csv(training_args, monkeypatch, version, columns):
    artifact = {"pipeline": ContractModel(columns), "feature_version": version,
                "model_version": "contract-test", "routing_version": "frozen-routing",
                "thresholds": [.5, .9], "predict_kwargs": {},
                "metadata": {"splits": {"test": {"rows": 1}}}}
    path = Path(training_args.artifact)
    joblib.dump(artifact, path)
    Path(f"{path}.sha256").write_text(hashlib.sha256(path.read_bytes()).hexdigest())
    monkeypatch.setattr("sys.argv", ["evaluate.py", "--artifact", str(path), "--csv",
                                     training_args.test_csv, "--output", training_args.report])
    evaluate.main()
    report = json.loads(Path(training_args.report).read_text())
    assert report["rows"] == report["metrics"]["rows"] == 10
    assert report["evaluation_dataset_sha256"] == hashlib.sha256(
        Path(training_args.test_csv).read_bytes()).hexdigest()
    assert report["feature_version"] == version
    assert "pr_auc" in report["metrics"] and "average_precision" in report["metrics"]
    assert "Trapezoidal" in report["metric_definitions"]["pr_auc"]


def test_summary_preserves_historical_gate_and_is_idempotent():
    historical = "# Historical\n\nGate: AP >= 0.70\n\n| old | 0.7804 |\n\n"
    trailing = "\n\n## Other notes\nPreserve these too.\n"
    document = historical + START + "\nPending\n" + END + trailing
    replacement = START + "\nMeasured\n" + END
    updated = update_document(document, replacement)
    assert updated == historical + replacement + trailing
    assert update_document(updated, replacement) == updated
    assert update_document(historical, replacement).startswith(historical.rstrip())


@pytest.mark.parametrize("document", [START, END, END + START, START + END + START + END])
def test_summary_rejects_malformed_markers(document):
    with pytest.raises(ValueError):
        update_document(document, START + END)


@pytest.mark.parametrize("separate_app_release", [False, True])
def test_cloud_job_evaluates_versions_on_same_full_csv_and_keeps_gate(
    tmp_path, monkeypatch, separate_app_release,
):
    release, champion = "a" * 40, "b" * 40
    data = tmp_path / "data" / "sparkov-v1"
    data.mkdir(parents=True)
    for filename in ["fraudTrain.csv", "fraudTest.csv"]:
        (data / filename).write_text("already downloaded")
    pointer = {"release_id": champion}
    if separate_app_release:
        pointer = {"release_id": "c" * 40, "model_release_id": champion}
    (tmp_path / "champion.json").write_text(json.dumps(pointer))
    monkeypatch.setenv("RELEASE_ID", release)
    monkeypatch.setenv("ML_MAX_REVIEW_RATE", ".05")
    monkeypatch.setattr(ml_job, "Path", lambda value: tmp_path if value == "/mnt/ml" else Path(value))
    baseline_dir = tmp_path / "runs" / champion
    baseline_dir.mkdir(parents=True)
    baseline_artifact = baseline_dir / "model.joblib"
    baseline_artifact.write_bytes(b"champion")
    (baseline_dir / "candidate_evaluation.json").write_text(json.dumps({
        "artifact": str(baseline_artifact), "evaluation_dataset_sha256": "same-test",
        "artifact_sha256": hashlib.sha256(b"champion").hexdigest(),
    }))
    calls = []

    def run(command, check):
        assert check
        calls.append(command)
        if command[1] == "ml/evaluate.py":
            output = Path(command[command.index("--output") + 1])
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(json.dumps({"artifact": command[command.index("--artifact") + 1],
                                          "evaluation_dataset_sha256": "same-test"}))

    def compare(candidate, baseline, *, max_review_rate):
        assert release in candidate["artifact"] and champion in baseline["artifact"]
        assert max_review_rate == .05
        return {"passed": True, "checks": {"test_gate_called": True}}

    monkeypatch.setattr(ml_job.subprocess, "run", run)
    monkeypatch.setattr(ml_job, "compare", compare)
    ml_job.main()
    training, candidate = calls
    assert training[training.index("--threads") + 1] == "4"
    assert "--train-rows" not in training and "--test-rows" not in training
    assert candidate[candidate.index("--csv") + 1] == str(data / "fraudTest.csv")
    gate = json.loads((tmp_path / "runs" / release / "gate.json").read_text())
    assert gate["passed"] and gate["baseline_release_id"] == champion
