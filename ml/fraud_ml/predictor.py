"""Load the saved baseline and score transactions without fitting a model."""

import joblib
from threadpoolctl import threadpool_limits

from fraud_ml.features import FEATURES, prepare_features


class BaselinePredictor:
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
        """Return fraud scores; the caller applies the saved threshold."""
        features = prepare_features(transactions)
        with threadpool_limits(limits=1):
            return self.model.predict_proba(features)[:, 1]
