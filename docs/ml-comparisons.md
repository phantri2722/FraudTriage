# Fraud scoring model comparisons

LightGBM (`lightgbm-recall-3ca31e006fc1`) is the current scorer. The November 23 release promoted it over CatBoost. The Colab reproduction matched the release test metrics and the two routing cutoffs. [Release evaluation and deployment](https://github.com/phantri2722/FraudTriage/actions/runs/45144904011) · [LightGBM notebook](../ml/notebooks/lightgbm.ipynb)

## Evaluation protocol

The Sparkov training CSV was split chronologically into 1,037,340 training transactions and 259,335 validation transactions. The later test CSV contains 555,719 transactions and 2,145 frauds (0.386%). LightGBM uses 24 features built from the current transaction and earlier card activity, with empty account history at the start of each split. [Feature definitions](../ml/fraud_ml/lightgbm_features.py)

The LightGBM validation policy targets 4% total review (Medium and High) and 0.5% High. It sets the Medium cutoff to `5.834903326462805e-06` and the High cutoff to `0.9867206976323646`. Test routing uses those fixed cutoffs. Recall among the top 1% is a separate ranking metric computed on each split. [Model and routing details](ml-evaluation.md)

## Current LightGBM performance

| Metric | Validation | Test |
| --- | ---: | ---: |
| PR-AUC (trapezoidal) | 0.983405 | 0.967297 |
| Average Precision | 0.983409 | 0.967301 |
| Recall among the top 1% of scores | 98.63% | 98.41% |
| Review precision | 14.83% | 11.69% |
| Review recall | 100.00% | 99.49% |
| Review F1 | 0.258249 | 0.209246 |
| Transactions reviewed | 10,373 (4.00%) | 18,252 (3.28%) |
| False alerts | 8,835 | 16,118 |
| Frauds caught | 1,538 | 2,134 |
| Frauds missed | 0 | 11 |

Validation results come from the Colab reproduction. Test results were also verified against the release report. [Release evaluation](https://github.com/phantri2722/FraudTriage/actions/runs/45144904011)

| Test queue | Transactions | Frauds | Legitimate transactions | Precision |
| --- | ---: | ---: | ---: | ---: |
| High | 1,699 | 1,688 | 11 | 99.35% |
| Medium | 16,553 | 446 | 16,107 | 2.69% |
| Low | 537,467 | 11 | 537,456 | — |

High alone caught 78.69% of all test frauds. Medium added 446 detections at about one fraud per 37 reviews. The test confusion matrix for Medium + High was `[[537456, 16118], [11, 2134]]` in `[[TN, FP], [FN, TP]]` order.

## CatBoost and XGBoost comparisons

| Test metric | Original CatBoost (59 features) | CatBoost (24 features) | XGBoost (24 features) | LightGBM (24 features) |
| --- | ---: | ---: | ---: | ---: |
| PR-AUC | 0.928313 | 0.965081 | 0.961825 | **0.967297** |
| Average Precision | 0.928322 | 0.965086 | 0.961829 | **0.967301** |
| Recall among the top 1% of scores | 96.18% | 98.04% | 97.76% | **98.41%** |
| Review precision at each model's cutoffs | 8.43% | 11.61% | 11.12% | **11.69%** |
| Test reviews at each model's cutoffs | 25,264 | 18,323 | 19,132 | **18,252** |
| Frauds caught at each model's cutoffs | 2,129 | 2,128 | 2,127 | **2,134** |
| Frauds caught at exactly 18,252 reviews | — | 2,128 | 2,125 | **2,134** |
| Recall at exactly 18,252 reviews | — | 99.21% | 99.07% | **99.49%** |

The original CatBoost figures come from the release comparison. The 24-feature CatBoost run reused the original model hyperparameters and adopted LightGBM's feature pipeline and review quotas. It closed about 94% of the original PR-AUC gap. [Release comparison](https://github.com/phantri2722/FraudTriage/actions/runs/45144904011) · [24-feature CatBoost notebook](../ml/notebooks/catboost-lightgbm-features.ipynb)

XGBoost 3.4.1 used the same 24 features and validation quotas with one fixed CPU configuration. It achieved a validation PR-AUC of 0.980980, with 548 trees selected by early stopping on validation AUCPR. At its own cutoffs, it caught 2,127 frauds, missed 18, and generated 17,005 false alerts. At exactly 18,252 reviews, LightGBM caught six more frauds than CatBoost and nine more than XGBoost. These results compare the configurations tested. [24-feature XGBoost notebook](../ml/notebooks/xgboost-lightgbm-features.ipynb)

## LightGBM with 24 vs. 73 features

The 73-feature experiment kept the original 24 feature calculations and added the 49 CatBoost-only features. Both runs used the same LightGBM hyperparameters, chronological split, and validation review quotas. Early stopping selected 592 trees for the expanded model. [73-feature notebook](../ml/notebooks/lightgbm-73-features.ipynb)

| Metric | 24 features | 73 features |
| --- | ---: | ---: |
| Validation PR-AUC | 0.983405 | 0.963284 |
| Test PR-AUC | 0.967297 | 0.932266 |
| Test recall among the top 1% of scores | 98.41% | 95.29% |
| Test reviews at validation cutoffs | 18,252 | 13,955 |
| Test review precision at validation cutoffs | 11.69% | 15.03% |
| Test review recall at validation cutoffs | 99.49% | 97.76% |
| Test frauds missed at validation cutoffs | 11 | 48 |
| Test frauds caught at exactly 18,252 reviews | 2,134 | 2,107 |
| Test recall at exactly 18,252 reviews | 99.49% | 98.23% |

The 73-feature run had higher precision at its own cutoffs while sending 4,297 fewer transactions to review. At equal workload, it caught 27 fewer frauds. The 24-feature model remains the benchmark. This experiment measures the effect of adding all 49 inputs together. The contribution of individual features remains unknown.

## Medium queue experiment

With every LightGBM High alert reviewed, LightGBM caught more Medium frauds than Random Forest at each reduced daily budget on validation and test. On test, reviewing half of each day's Medium queue in LightGBM score order reduced false Medium alerts by 8,320 (51.7%) compared with full review. Overall recall fell from 99.49% to 99.11%, equivalent to eight additional missed frauds in the replay.

The Sparkov test has informed model selection and review policy experiments. A fresh labeled period is needed to estimate future recall and analyst workload.
