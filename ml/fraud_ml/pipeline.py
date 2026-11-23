"""Build the selected, fixed-parameter LightGBM model."""

import lightgbm as lgb
import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OrdinalEncoder

BEST_LIGHTGBM_PARAMS = {
    "objective": "binary", "metric": "average_precision", "boosting_type": "gbdt",
    "random_state": 42, "num_leaves": 114, "max_depth": 11,
    "learning_rate": 0.05727634609647072, "min_child_samples": 29,
    "subsample": 0.9417189367494597, "colsample_bytree": 0.6095130400957796,
    "reg_alpha": 0.12487867572732689, "reg_lambda": 0.0025795592335068978,
    "scale_pos_weight": 1.6361971523298013, "verbose": -1,
}


def build_model(thread_count=4, iterations=600):
    """Use the frozen winning LightGBM configuration; no search is performed."""
    return lgb.LGBMClassifier(**BEST_LIGHTGBM_PARAMS, n_jobs=thread_count,
                              n_estimators=iterations)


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
