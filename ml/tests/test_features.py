import pandas as pd
from fraud_ml.features import features, payload


def test_label_and_identity_do_not_change_features():
    row = {
        "trans_num": "one",
        "trans_date_trans_time": "2020-06-22 01:00:00",
        "amt": 100,
        "category": "shopping_net",
        "lat": 10,
        "long": 106,
        "merch_lat": 11,
        "merch_long": 107,
        "is_fraud": 1,
        "cc_num": "secret",
    }
    original = features(pd.DataFrame([row]))
    changed = features(pd.DataFrame([{**row, "is_fraud": 0, "cc_num": "other"}]))
    pd.testing.assert_frame_equal(original, changed)
    online = payload(row)
    assert "is_fraud" not in online and "cc_num" not in online
    pd.testing.assert_frame_equal(original, features(pd.DataFrame([online])))


def test_no_future_rows_used():
    row = {
        "trans_date_trans_time": "2020-06-22 01:00:00",
        "amt": 100,
        "category": "shopping_net",
        "lat": 10,
        "long": 106,
        "merch_lat": 11,
        "merch_long": 107,
    }
    alone = features(pd.DataFrame([row]))
    combined = features(pd.DataFrame([row, {**row, "trans_date_trans_time": "2030-01-01"}]))
    pd.testing.assert_frame_equal(alone, combined.iloc[:1])
