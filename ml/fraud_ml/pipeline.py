"""Build the same preprocessing and gradient boosting pipeline as the notebook."""

import numpy as np
from catboost import CatBoostClassifier
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OrdinalEncoder

from fraud_ml.features import CATEGORICAL


def build_model(task_type="CPU", thread_count=4, iterations=600):
    """One fixed CatBoost configuration; validation controls early stopping."""
    params = {
        "iterations": iterations, "depth": 10, "learning_rate": 0.037478113360623636,
        "l2_leaf_reg": 7.976195410250031, "scale_pos_weight": 243.9498941564189,
        "bagging_temperature": 0.8948273504276488,
        "random_strength": 1.9947499470277128, "border_count": 240,
        "cat_features": CATEGORICAL, "eval_metric": "PRAUC", "random_seed": 42,
        "verbose": 100, "allow_writing_files": False, "thread_count": thread_count,
        "task_type": task_type,
    }
    if task_type == "GPU":
        params["gpu_ram_part"] = .65
    return CatBoostClassifier(**params)


def build_pipeline(random_state=42):
    """Frozen v1 baseline for historical notebooks, not used by training anymore."""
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
