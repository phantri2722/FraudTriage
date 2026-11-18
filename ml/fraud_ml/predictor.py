import hashlib
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from fraud_ml.features import (
    FEATURE_VERSION,
    FEATURES,
    LEGACY_FEATURES,
    LEGACY_VERSION,
    features,
    online_features,
    prepare_features,
)


class Predictor:
    def __init__(self, path: str | Path, verify_checksum: bool = False):
        path = Path(path)
        if verify_checksum:
            expected = Path(f"{path}.sha256").read_text(encoding="utf-8").strip()
            actual = hashlib.sha256(path.read_bytes()).hexdigest()
            if expected != actual:
                raise ValueError("Model artifact checksum mismatch")
        self.artifact = joblib.load(path)
        if self.artifact["feature_version"] not in {FEATURE_VERSION, LEGACY_VERSION}:
            raise ValueError("Incompatible feature version")
        self.supports_history = self.artifact["feature_version"] == FEATURE_VERSION
        self.feature_version = self.artifact["feature_version"]
        self.version = self.artifact["model_version"]
        self.routing_version = self.artifact["routing_version"]
        self.thresholds = self.artifact["thresholds"]

    def transform(self, rows: pd.DataFrame) -> pd.DataFrame:
        return features(rows) if self.supports_history else prepare_features(rows)

    def predict(self, transaction: dict, history: dict | None = None) -> tuple[float, dict]:
        if self.supports_history:
            snapshot = online_features(transaction, history)
            frame = pd.DataFrame([snapshot], columns=FEATURES)
        else:
            frame = prepare_features(pd.DataFrame([transaction]))
        with threadpool_limits(limits=1):
            score = float(self.artifact["pipeline"].predict_proba(
                frame, **self.artifact.get("predict_kwargs", {}),
            )[0, 1])
        if not np.isfinite(score) or not 0 <= score <= 1:
            raise ValueError("Invalid model output")
        return score, frame.iloc[0].to_dict()


class BaselinePredictor:
    """Compatibility loader for the upstream notebook's binary artifact."""

    def __init__(self, artifact_path):
        baseline = joblib.load(artifact_path)
        if baseline["features"] != LEGACY_FEATURES:
            raise ValueError(f"The baseline must use these features in order: {LEGACY_FEATURES}")
        self.model = baseline["model"]
        if list(self.model.feature_names_in_) != LEGACY_FEATURES:
            raise ValueError("The model inputs do not match the saved feature list.")
        self.threshold = baseline["threshold"]
        self.sklearn_version = baseline["sklearn_version"]

    def predict_scores(self, transactions):
        features = prepare_features(transactions)
        with threadpool_limits(limits=1):
            return self.model.predict_proba(features)[:, 1]
