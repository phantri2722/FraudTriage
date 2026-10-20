"""The three inputs used by the baseline model."""

import pandas as pd

FEATURES = ["amt", "category", "trans_time"]


def prepare_features(transactions):
    """Use amount, category, and the hour from the reported transaction time."""
    features = transactions[["amt", "category"]].copy()
    transaction_time = pd.to_datetime(transactions["trans_date_trans_time"], errors="raise")
    features["trans_time"] = transaction_time.dt.hour
    return features[FEATURES]
