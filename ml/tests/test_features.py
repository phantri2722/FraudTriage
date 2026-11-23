import copy
import json

import numpy as np
import pandas as pd
import pytest
from fraud_ml.features import load_rows, payload
from fraud_ml.lightgbm_features import FEATURES, update_history
from fraud_ml.lightgbm_features import online as online_features
from fraud_ml.lightgbm_features import prepare as features


def transaction(**changes):
    return {
        "trans_num": "one", "trans_date_trans_time": "2020-06-22 01:00:00",
        "amt": 100., "category": "shopping_net", "lat": 10., "long": 106.,
        "merch_lat": 11., "merch_long": 107., "is_fraud": 1,
        "account_token": "account-one", "merchant_token": "merchant-one",
        "city_token": "city-one", "gender": "F", "state": "CA", "job": "Engineer",
        "dob": "1980-01-01", "city_pop": 1000, **changes,
    }


def test_labels_and_raw_identifiers_never_become_features_or_wire_inputs():
    row = transaction(cc_num="secret", first="secret", street="secret")
    original = online_features(row)
    changed = online_features({**row, "is_fraud": 0, "cc_num": "other", "trans_num": "other"})
    assert original == changed
    assert len(FEATURES) == 24 and set(original) == set(FEATURES)
    assert not {"cc_num", "is_fraud", "account_token", "merchant_token", "city_token"} & set(original)
    wire = payload(row)
    assert not {"cc_num", "first", "street", "is_fraud", "trans_num"} & set(wire)
    assert online_features(wire) == original
    assert payload(row, namespace="other-run")["account_token"] != wire["account_token"]


def test_history_uses_only_prior_values_and_does_not_mutate_input():
    first = transaction(amt=10.)
    h = update_history(None, first)
    before = copy.deepcopy(h)
    second = transaction(amt=1000., trans_date_trans_time="2020-06-22 02:00:00")
    snapshot = online_features(second, h)
    assert snapshot["amt_mean_24h"] == 10.
    assert snapshot["txn_count_24h"] == 1
    assert snapshot["amt_ratio_to_card_mean"] == 100.
    updated = update_history(h, second)
    assert updated["lgbm_amount_sum"] == 1010.
    assert h == before
    assert json.loads(json.dumps(updated)) == updated


def test_batch_and_online_features_match_across_accounts_and_restart():
    rows = [transaction(), transaction(account_token="account-two", amt=20.),
            transaction(trans_date_trans_time="2020-06-22 02:00:00", amt=5.),
            transaction(trans_date_trans_time="2020-06-23 03:00:00", amt=200.,
                        merchant_token="new-merchant", category="food_dining")]
    frame = features(pd.DataFrame(rows))
    histories = {}
    for i, row in enumerate(rows):
        account = row["account_token"]
        h = json.loads(json.dumps(histories.get(account)))
        expected = online_features(row, h)
        pd.testing.assert_series_equal(frame.iloc[i], pd.Series(expected), check_names=False)
        histories[account] = update_history(h, row)
    assert frame.iloc[-1].txn_count_24h == 0
    assert frame.iloc[-1].txn_count_7d == 2


def test_future_rows_cannot_change_earlier_features():
    row = transaction()
    alone = features(pd.DataFrame([row]))
    future = transaction(trans_date_trans_time="2030-01-01", amt=1e9)
    together = features(pd.DataFrame([row, future]))
    pd.testing.assert_frame_equal(alone, together.iloc[:1])
    assert alone.iloc[0].amt_dev_from_card_mean == 0.
    assert np.isfinite(alone.select_dtypes(include="number")).all().all()


@pytest.mark.parametrize("timestamp", ["2020-06-22 00:00:00", "2020-06-22 01:00:00"])
def test_late_or_equal_account_timestamp_is_rejected(timestamp):
    h = update_history(None, transaction())
    row = transaction(trans_date_trans_time=timestamp)
    with pytest.raises(ValueError, match="late"):
        online_features(row, h)
    with pytest.raises(ValueError, match="late"):
        update_history(h, row)


def test_csv_loader_drops_raw_identity_and_preserves_account_grouping(tmp_path):
    row = transaction()
    for name in ["account_token", "merchant_token", "city_token"]:
        row.pop(name)
    raw = {**row, "cc_num": "1234567890123456", "merchant": "shop", "city": "home"}
    path = tmp_path / "transactions.csv"
    pd.DataFrame([raw]).to_csv(path, index=False)
    loaded = load_rows(path)
    assert not {"cc_num", "merchant", "city"} & set(loaded.columns)
    assert loaded.iloc[0].account_token.startswith("tok-")
    assert len(loaded.iloc[0].account_token) == 68
    assert payload(loaded.iloc[0])["account_token"] != raw["cc_num"]
    json.dumps(payload(loaded.iloc[0]))
