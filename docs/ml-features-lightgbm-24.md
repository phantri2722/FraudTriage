# LightGBM 24-feature reference

The current LightGBM scorer uses schema `lightgbm-velocity-24-v1` with **4 raw features and 20 engineered features**. Raw features retain the source value after type conversion. Engineered features derive a value from the current row, history, or both. [Feature implementation](../ml/fraud_ml/lightgbm_features.py) · [Colab notebook](../ml/notebooks/lightgbm.ipynb)

## How to build the inputs

- Parse `trans_date_trans_time` and `dob`. Group transactions by `cc_num` or `account_token` and count merchants using `merchant` or `merchant_token`. Use `lat`, `long`, `merch_lat`, `merch_long`, and `city_pop` for geographic calculations. The table gives the exact columns passed to the model.
- Process each card chronologically, using `trans_num` as the benchmark tie-breaker for equal timestamps. Use timezone-naive timestamps, as in Sparkov. The benchmark starts train, validation, and test with empty history. For online scoring, create the feature row before updating history with the current transaction.
- A rolling window of width W includes timestamps from `t − W` inclusive to `t` exclusive. Previous-transaction features and the all-history mean follow transaction order, so a preceding row at the same timestamp can contribute to those features. Keep the previous merchant location and timestamp, up to seven days of recent events, and the cumulative count and amount sum.
- For Haversine distance, convert latitude and longitude to radians. Compute `a = sin²(Δlat / 2) + cos(lat1) × cos(lat2) × sin²(Δlon / 2)`. The distance is `2 × 6371.0088 × asin(sqrt(clip(a, 0, 1)))` in kilometers. The model keeps fractional kilometers. `log1p(x)` means the natural logarithm of `1 + x`.

## Features in model input order

| # | Feature | Type | Definition and calculation |
| ---: | --- | --- | --- |
| 1 | `amt` | Raw | Current transaction amount in source currency units. Use the source `amt` as a number. |
| 2 | `amt_log` | Engineered | Log-transformed amount. Compute `log1p(max(0, amt))`. |
| 3 | `hour` | Engineered | Extract the hour, from 0 to 23, from the current timestamp. |
| 4 | `day_of_week` | Engineered | Extract the weekday from the current timestamp. Monday is 0 and Sunday is 6. |
| 5 | `is_night` | Engineered | Set to 1 when `hour >= 22` or `hour < 6`, otherwise 0. |
| 6 | `is_weekend` | Engineered | Set to 1 when `day_of_week >= 5`, otherwise 0. |
| 7 | `age` | Engineered | Approximate age in fractional years. Divide the whole-day difference between the transaction timestamp and `dob` by 365.25. Clip to 0–120. |
| 8 | `city_pop_log` | Engineered | Log-transformed cardholder city population. Compute `log1p(max(0, city_pop))`. |
| 9 | `dist_home_merchant_km` | Engineered | Haversine distance between the cardholder coordinates `(lat, long)` and merchant coordinates `(merch_lat, merch_long)` on the current row. |
| 10 | `dist_from_prev_txn_km` | Engineered | Haversine distance between the current and previous merchant locations for this card. Use 0 if there is no previous transaction. |
| 11 | `txn_count_1h` | Engineered | Count this card's prior transactions in the 1-hour window. Use 0 for an empty window. |
| 12 | `txn_count_24h` | Engineered | Count this card's prior transactions in the 24-hour window. Use 0 for an empty window. |
| 13 | `txn_count_7d` | Engineered | Count this card's prior transactions in the 7-day window. Use 0 for an empty window. |
| 14 | `amt_sum_1h` | Engineered | Sum this card's prior transaction amounts in the 1-hour window. Use 0 for an empty window. |
| 15 | `amt_sum_24h` | Engineered | Sum this card's prior transaction amounts in the 24-hour window. Use 0 for an empty window. |
| 16 | `amt_sum_7d` | Engineered | Sum this card's prior transaction amounts in the 7-day window. Use 0 for an empty window. |
| 17 | `amt_mean_24h` | Engineered | Mean amount in the 24-hour window. Compute `amt_sum_24h / txn_count_24h` when the count is positive, otherwise 0. |
| 18 | `secs_since_prev_txn` | Engineered | Seconds between the current and previous timestamps for this card. Use −1 if there is no previous transaction. |
| 19 | `amt_dev_from_card_mean` | Engineered | Current amount minus the mean amount over all prior transactions for this card. With no history, use the current amount as the mean, producing 0. |
| 20 | `amt_ratio_to_card_mean` | Engineered | Current amount divided by the mean amount over all prior transactions for this card. Use 1 when the mean is zero or history is empty. Cap the ratio at 1,000. |
| 21 | `distinct_merchants_24h` | Engineered | Count distinct merchant identifiers for this card in the 24-hour window. Use 0 for an empty window. |
| 22 | `category` | Raw | Current transaction's merchant category. Use the source `category` as a categorical input. |
| 23 | `gender` | Raw | Cardholder gender value. Use the source `gender` as a categorical input. |
| 24 | `state` | Raw | Cardholder state code. Use the source `state` as a categorical input. |
