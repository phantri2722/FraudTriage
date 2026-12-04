# CatBoost 59-feature reference

The original CatBoost scorer used schema `catboost-causal-account-v2` with **5 raw features and 54 engineered features**. Raw features retain the source value after type conversion. Engineered features derive a value from the current row, history, or both. [Original feature implementation](https://github.com/phantri2722/FraudTriage/blob/f48b6459aa4f6c199713bdf88ac4aa7383009e98/ml/fraud_ml/features.py) · [Colab notebook](../ml/notebooks/catboost.ipynb)

## How to build the inputs

- Parse `trans_date_trans_time` and `dob`. Group by `cc_num` or `account_token`, and track merchant and cardholder city identifiers using `merchant` or `merchant_token` and `city` or `city_token`. Sort by timestamp and `trans_num`, which breaks timestamp ties. The table gives the exact columns passed to the model.
- Build each row from the current transaction and prior state, then update the card's state. The Sparkov benchmark starts each split with empty history. Card history spans all prior transactions in the split, with a separate count for the current calendar date.
- Keep the previous timestamp, merchant location, and category, along with transaction counts, night count, and sets of previously seen merchants and cities. Maintain running amount and distance statistics per card and amount statistics per card and category. The mean defaults to 0 for empty history. Standard deviation is the sample standard deviation, with denominator `n − 1` and a default of 1 when fewer than two observations exist.
- For rounded Haversine distance, convert latitude and longitude to radians. Compute `a = sin²(Δlat / 2) + cos(lat1) × cos(lat2) × sin²(Δlon / 2)`, then calculate `2 × 6371 × asin(sqrt(clip(a, 0, 1)))` in kilometers. Apply Python's `round` to both current and historical distances. `log1p(x)` means the natural logarithm of `1 + x`.
- An indicator is 1 when its condition is true and 0 otherwise. CatBoost treats `category`, `state`, `job`, and `age_group` as categorical inputs.

## Features in model input order

| # | Feature | Type | Definition and calculation |
| ---: | --- | --- | --- |
| 1 | `category` | Raw | Current transaction's merchant category. Use the source `category` as a string. |
| 2 | `amt` | Raw | Current transaction amount in source currency units. Cast the source `amt` to a float. |
| 3 | `gender` | Engineered | Binary encoding of the source gender value. Set to 1 for `M` and 0 otherwise. |
| 4 | `state` | Raw | Cardholder state code. Use the source `state` as a string. |
| 5 | `has_history` | Engineered | Set to 1 when the card has any prior transactions. |
| 6 | `city_pop` | Raw | Cardholder city population. Use the source `city_pop` as an integer. |
| 7 | `job` | Raw | Cardholder job title. Use the source `job` as a string. |
| 8 | `age` | Engineered | Approximate age in whole years. Floor-divide the whole-day difference between the timestamp and `dob` by 365. Clip to 18–100. |
| 9 | `distance_km` | Engineered | Rounded Haversine distance from the current row's cardholder coordinates to its merchant coordinates. |
| 10 | `dist_from_last_trans` | Engineered | Rounded Haversine distance between the current and previous merchant locations for the card. Use 0 with no prior transaction. |
| 11 | `trans_today` | Engineered | Count the card's prior transactions on the current calendar date, then add 1 for the current transaction. Start at 1 on a new date. |
| 12 | `time_since_last_min` | Engineered | Seconds since the previous card transaction divided by 60. Use 1,440 minutes with no prior transaction. |
| 13 | `is_rapid_succession` | Engineered | Set to 1 when `time_since_last_min < 5`. |
| 14 | `high_daily_activity` | Engineered | Set to 1 when `trans_today > 3`. |
| 15 | `time_since_last_trans_hr` | Engineered | Whole hours since the previous card transaction. Floor-divide `time_since_last_min` by 60. The first-transaction default is 24. |
| 16 | `km_per_hour` | Engineered | Merchant-to-merchant speed proxy. Compute `dist_from_last_trans / (time_since_last_trans_hr + 1)`. |
| 17 | `is_impossible_travel` | Engineered | Set to 1 when `km_per_hour > 500`. |
| 18 | `hour` | Engineered | Extract the hour, from 0 to 23, from the current timestamp. |
| 19 | `day_of_week` | Engineered | Extract the weekday from the current timestamp. Monday is 0 and Sunday is 6. |
| 20 | `month` | Engineered | Extract the calendar month, from 1 to 12, from the current timestamp. |
| 21 | `is_weekend` | Engineered | Set to 1 when `day_of_week >= 5`. |
| 22 | `is_night` | Engineered | Set to 1 from 21:00 through 06:59, using `hour >= 21` or `hour <= 6`. |
| 23 | `is_midnight` | Engineered | Set to 1 when `hour <= 3`. |
| 24 | `is_high_amount` | Engineered | Set to 1 when `amt > 50`. |
| 25 | `is_very_high_amount` | Engineered | Set to 1 when `amt > 100`. |
| 26 | `is_local` | Engineered | Set to 1 when `distance_km < 10`. |
| 27 | `is_short_travel` | Engineered | Set to 1 when `10 <= distance_km < 100`. |
| 28 | `is_medium_travel` | Engineered | Set to 1 when `100 <= distance_km < 500`. |
| 29 | `is_long_travel` | Engineered | Set to 1 when `distance_km >= 500`. |
| 30 | `age_group` | Engineered | Bucket age into `young` (18–25), `young_adult` (26–35), `middle` (36–50), `senior` (51–65), or `elderly` (66–100). |
| 31 | `trans_num_per_card` | Engineered | Count all prior transactions for the card, then add 1 for the current transaction. |
| 32 | `user_night_rate` | Engineered | Divide the card's prior night transaction count by its prior transaction count. Use the `is_night` definition above and return 0 with no history. |
| 33 | `night_anomaly` | Engineered | Set to 1 when the current transaction is at night and `user_night_rate < 0.1`. This can be 1 on the first transaction. |
| 34 | `amt_log` | Engineered | Log-transformed current amount. Compute `log1p(amt)`. |
| 35 | `amt_mean_card` | Engineered | Mean of all prior amounts for the card. Use 0 with no history. |
| 36 | `amt_std_card` | Engineered | Sample standard deviation of prior amounts for the card. Use 1 with fewer than two prior transactions. |
| 37 | `amt_max_card` | Engineered | Largest prior amount for the card. Use 0 with no history. |
| 38 | `amt_zscore` | Engineered | Compute `(amt − amt_mean_card) / (amt_std_card + 0.01)`. Use 0 with no history. |
| 39 | `amt_ratio_to_max` | Engineered | Compute `amt / (amt_max_card + 1)`. Use 0 with no history. |
| 40 | `unusual_amount` | Engineered | Set to 1 when `amt_zscore > 2`. |
| 41 | `very_unusual_amount` | Engineered | Set to 1 when `amt_zscore > 3`. |
| 42 | `distance_mean_card` | Engineered | Mean of prior cardholder-to-merchant distances for the card. Use 0 with no history. |
| 43 | `distance_std_card` | Engineered | Sample standard deviation of prior cardholder-to-merchant distances. Use 1 with fewer than two prior transactions. |
| 44 | `distance_zscore` | Engineered | Compute `(distance_km − distance_mean_card) / (distance_std_card + 0.01)`. Use 0 with no history. |
| 45 | `unusual_location` | Engineered | Set to 1 when `distance_zscore > 2`. |
| 46 | `category_switch` | Engineered | Set to 1 when the current category differs from the previous category or when there is no prior transaction. |
| 47 | `merchant_first_use` | Engineered | Set to 1 when the current merchant identifier has never appeared in this card's prior history. |
| 48 | `city_first_use` | Engineered | Set to 1 when the current cardholder city identifier has never appeared in this card's prior history. |
| 49 | `category_first_use` | Engineered | Set to 1 when the current transaction category has never appeared in this card's prior history. |
| 50 | `high_amt_night` | Engineered | Set to 1 when `amt > 100` and `is_night = 1`. |
| 51 | `high_amt_far` | Engineered | Set to 1 when `amt > 100` and `distance_km > 100`. |
| 52 | `new_merchant_high_amt` | Engineered | Set to 1 when `merchant_first_use = 1` and `amt > 100`. |
| 53 | `rapid_high_amt` | Engineered | Set to 1 when `time_since_last_min < 5` and `amt > 100`. |
| 54 | `weekend_night` | Engineered | Compute `is_weekend × is_night`. |
| 55 | `amt_distance_product` | Engineered | Compute `log1p(amt × distance_km)`. |
| 56 | `amt_zscore_category` | Engineered | Compute `(amt − category_mean) / (category_std + 0.01)` from the card's prior amounts in the current category. Use 0 with no prior transactions in that category. The category standard deviation defaults to 1 for a single prior observation. |
| 57 | `is_dormant_reactivation` | Engineered | Set to 1 when the card has prior history, more than 10,080 minutes (7 days) have elapsed since the previous transaction, and `amt > amt_mean_card`. |
| 58 | `new_category_high_amt` | Engineered | Set to 1 when `category_first_use = 1` and `amt > 100`. |
| 59 | `new_city_high_amt` | Engineered | Set to 1 when `city_first_use = 1` and `amt > 100`. |
