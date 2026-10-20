"""Build the same preprocessing and gradient boosting pipeline as the notebook."""

import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OrdinalEncoder


def build_pipeline(random_state=42):
    """Return an unfitted baseline pipeline with the original model settings."""
    preprocessing = ColumnTransformer([
        (
            "category",
            OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=np.nan),
            ["category"],
        ),
        ("numeric", "passthrough", ["amt", "trans_time"]),
    ])
    return make_pipeline(
        preprocessing,
        HistGradientBoostingClassifier(
            categorical_features=[0],  # The encoder puts category in the first column.
            max_iter=100,
            max_leaf_nodes=15,
            learning_rate=0.1,
            l2_regularization=1.0,
            early_stopping=False,
            random_state=random_state,
        ),
    )
