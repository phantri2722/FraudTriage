import hashlib
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from fraud_ml.features import FEATURE_VERSION, FEATURES, features, prepare_features


class Predictor:
    def __init__(self, path: str | Path, verify_checksum: bool = False):
        path = Path(path)
        if verify_checksum:
            expected = Path(f"{path}.sha256").read_text(encoding="utf-8").strip()
            actual = hashlib.sha256(path.read_bytes()).hexdigest()
            if expected != actual:
                raise ValueError("Model artifact checksum mismatch")
        self.artifact = joblib.load(path)
        if self.artifact["feature_version"] != FEATURE_VERSION:
            raise ValueError("Incompatible feature version")
        self.version = self.artifact["model_version"]
        self.routing_version = self.artifact["routing_version"]
        self.thresholds = self.artifact["thresholds"]

    def predict(self, transaction: dict) -> tuple[float, dict]:
        frame = features(pd.DataFrame([transaction]))
        with threadpool_limits(limits=1):
            score = float(self.artifact["pipeline"].predict_proba(
                frame, **self.artifact.get("predict_kwargs", {}),
            )[0, 1])
        if not np.isfinite(score) or not 0 <= score <= 1:
            raise ValueError("Invalid model output")
        return score, frame.iloc[0].to_dict()

    def score(self, transaction: dict) -> tuple[float, str, dict]:
        """Compatibility API for the original local demo."""
        score, snapshot = self.predict(transaction)
        medium, high = self.thresholds
        risk = "high" if score >= high else "medium" if score >= medium else "low"
        return score, risk, snapshot


class BaselinePredictor:
    """Compatibility loader for the upstream notebook's binary artifact."""

    def __init__(self, artifact_path):
        baseline = joblib.load(artifact_path)
        if baseline["features"] != FEATURES:
            raise ValueError(f"The baseline must use these features in order: {FEATURES}")
        self.model = baseline["model"]
        if list(self.model.feature_names_in_) != FEATURES:
            raise ValueError("The model inputs do not match the saved feature list.")
        self.threshold = baseline["threshold"]
        self.sklearn_version = baseline["sklearn_version"]

    def predict_scores(self, transactions):
        features = prepare_features(transactions)
        with threadpool_limits(limits=1):
            return self.model.predict_proba(features)[:, 1]
