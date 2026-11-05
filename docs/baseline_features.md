# Baseline model features

The baseline model uses four features: **`amt`, `category`, `hour`, and
`weekday`**. They describe the amount, type, and timing of a transaction without
requiring account history. The selection follows the training-data exploration
in [EDA.md](../ml/data/EDA.md) and the saved outputs in
[eda.ipynb](../ml/data/eda.ipynb). Column meanings and the initial feature
assessment are documented in [Overview.md](../ml/data/Overview.md).

The **amount-only rule** is the comparison baseline. The four-feature baseline
model extends that rule's information with purchase category and calendar
context. This document explains feature selection; it does not report measured
performance for the four-feature model.

## Selected inputs

| Feature | Source | Meaning |
| --- | --- | --- |
| `amt` | `amt` | Transaction amount in dollars. |
| `category` | `category` | Purchase category, such as `shopping_net` or `gas_transport`. Treat this as categorical, without an artificial numerical order. |
| `hour` | Hour extracted from `trans_date_trans_time` | Hour of the transaction, from 0 to 23. |
| `weekday` | Weekday extracted from `trans_date_trans_time` | Day of the week, encoded consistently as Monday = 0 through Sunday = 6. |

`is_fraud` is the target, not an input feature.

## Why these features were chosen

### Amount: `amt`

Transaction amount provides a direct spending signal. In the training EDA,
transactions of at least $500 contain 3,648 fraud cases, or **48.60% of all
training fraud**. This supports using amount, but also shows why a single
high-amount rule is incomplete: it misses the remaining 51.40% of fraud.

Low-value fraud exists, and high-value legitimate purchases exist. Amount needs
context rather than an assumption that every larger transaction is riskier.

### Purchase context: `category`

Category changes how an amount should be interpreted. The training EDA records
opposite relationships in two categories:

| Category | Legitimate median amount | Fraud median amount |
| --- | ---: | ---: |
| `shopping_net` | $8.30 | $995.57 |
| `gas_transport` | $62.93 | $10.64 |

Fraudulent online-shopping transactions tend to have larger amounts, while
fraudulent fuel transactions tend to have smaller amounts. Combining `amt` and
`category` allows a model to learn category-specific patterns that an amount-only
rule cannot express.

Fraud prevalence also differs by category: the training EDA reports **1.7561%**
for `shopping_net`, **1.4458%** for `misc_net`, and **1.4098%** for `grocery_pos`.
These are observed training associations, not fixed fraud probabilities.

### Time of day: `hour`

Fraud is concentrated in particular hours. The training notebook reports that
**6,362 of 7,506 fraud cases (84.76%)** occur from 22:00 to before 04:00.

| Time window | Transactions | Fraud cases | Fraud rate |
| --- | ---: | ---: | ---: |
| Night: 22:00 to before 04:00 | 304,882 | 6,362 | 2.087% |
| Day: 04:00 to before 22:00 | 991,793 | 1,144 | 0.115% |

Most nighttime transactions are still legitimate. Hour therefore supplies risk
context rather than a rule that nighttime transactions are fraudulent.

The interaction with category and amount is also useful. For example, training
transactions in `shopping_net` with amount at least $500 have a fraud rate of
**38.64%**; restricting that group to nighttime raises the rate to **71.82%**,
but reduces fraud coverage from **22.82% to 19.38%** of all training fraud.
This illustrates the precision-versus-coverage trade-off behind combining the
features. These exploratory patterns are not validated detection rules.

Using the full hour retains more detail than a single day/night flag.

### Weekly context: `weekday`

Training fraud rates vary across weekdays:

| Weekday | Fraud rate |
| --- | ---: |
| Monday | 0.4648% |
| Tuesday | 0.5835% |
| Wednesday | 0.6554% |
| Thursday | 0.6844% |
| Friday | 0.7086% |
| Saturday | 0.6106% |
| Sunday | 0.4853% |

Weekday adds recurring calendar context that hour alone cannot describe. It is
available from the same timestamp and requires no additional data source or
historical state.

Its observed signal is weaker than the hour pattern. The EDA motivates including
it as a candidate feature; validation must establish whether it improves the
model beyond `amt`, `category`, and `hour`.

## Why keep the baseline to four features?

All four inputs are available when a transaction arrives, making the baseline
straightforward to train, interpret, and reproduce during scoring. Together,
they capture the main amount-category-time interactions identified by the EDA.

Other explored columns are left for later experiments:

- **Card history:** prior spending and transaction frequency show useful
  differences, but require ordered historical state and a policy for accounts
  without history. The card number itself is an identifier, not a numerical
  measurement.
- **Geographic distance:** median home-to-merchant distance is approximately
  **78.23 km for legitimate transactions and 77.93 km for fraud**, providing
  little aggregate separation in this exploration. This does not prove that all
  geographic features are unhelpful.
- **Names, addresses, and identifiers:** they add identity information or
  opportunities for memorization without being necessary for this initial model.
- **Other contextual fields:** merchant, age, occupation, and related fields can
  be evaluated later against this reference model.
- **Saved row index and target:** the index has no transaction meaning;
  including `is_fraud` would leak the answer.

## Timestamp and evaluation conventions

Derive both `hour` and `weekday` from **`trans_date_trans_time`** in training and
inference. The notebook identifies a seven-year calendar mismatch between that
column and `unix_time`. Although their clock times agree, their weekdays can
differ, so mixing timestamp sources would change feature meaning. Do not include
`unix_time` as an additional baseline input.

Sort explicitly by the chosen transaction timestamp before chronological
splitting: the notebook shows that source rows are not fully chronological under
`trans_date_trans_time`.

The supporting feature-pattern analyses use the training CSV. Their rates and
group examples are exploratory evidence, not model evaluation results. Fit
learned preprocessing on the training partition, assess the four-feature model
against the amount-only rule under the same evaluation protocol, and use
validation to check whether `weekday` adds value. Report performance on the
reserved test set after model and threshold decisions are fixed.
