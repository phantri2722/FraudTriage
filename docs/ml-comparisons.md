# Fraud scoring model comparisons

The current 24-feature LightGBM scorer (`lightgbm-recall-3ca31e006fc1`) leads the recorded Sparkov comparison. It caught 2,134 of 2,145 test frauds at exactly 18,252 reviews. The 24-feature CatBoost came closest at 2,128. Among the six Kaggle challengers, MLP caught the most frauds and Random Forest captured the most fraudulent transaction amount at that workload. [Release evaluation and deployment](https://github.com/phantri2722/FraudTriage/actions/runs/45144904011)

## Evaluation protocol

The chronological Sparkov split has 1,037,340 training transactions, 259,335 validation transactions, and 555,719 later test transactions. The test contains 2,145 labeled frauds (0.386%). Card history starts empty in each split. All eleven full-test configurations below use the same test rows. The nine 24-feature configurations share the LightGBM inputs. The original CatBoost uses 59 features, and the expanded LightGBM uses 73. [Metric definitions](ml-metrics.md) · [24-feature reference](ml-features-lightgbm-24.md) · [59-feature reference](ml-features-catboost-59.md)

Cutoffs are set on validation and stay fixed on test. The original CatBoost targeted 5% for total review and 1% for High. The other runs targeted 4% for total review and 0.5% for High. Actual test review counts vary. The current LightGBM's cutoffs are `5.834903326462805e-06` for Medium and `0.9867206976323646` for High. Ranking budgets have the same review count for all models. The top 0.5% contains 2,779 transactions, and the top 1% contains 5,558. [Routing details](ml-evaluation.md)

The six Kaggle notebooks selected their configurations on validation before scoring the test set. The prior CatBoost and XGBoost notebooks used fixed settings. A dash indicates a value unavailable in the recorded report. Fraud amounts show the face value of fraudulent transactions. Sparkov has already informed model selection, so a fresh labeled period is needed to estimate future performance.

For new Kaggle runs, attach Sparkov at `/kaggle/input/phantranquangtri/fraud-datasets`. Each training notebook writes `benchmark_report.json`, `validation_trials.csv`, and `test_tiers.csv` to `/kaggle/working/<model>/`. The JSON schema `fraudtriage-sparkov-kaggle-v2` uses `selected` for the validation result and cutoffs, and `test.metrics` and `test.tiers` for the test results. Rates use a 0–1 scale.

## Validation results

The Kaggle rows show the selected configuration. The 24-feature LightGBM and 59-feature CatBoost validation values come from the Colab reproductions. The release report independently verifies their test metrics.

| Model | PR-AUC | Average Precision | Recall@Top1% | Reviews | Review precision | Review recall | Review F1 | False alerts | Frauds missed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LightGBM (24) | 0.9834 | 0.9834 | 98.63% | 10,373 | 14.83% | 100.00% | 0.2582 | 8,835 | 0 |
| CatBoost (24) | 0.9818 | 0.9818 | 98.57% | 10,373 | 14.80% | 99.80% | 0.2577 | 8,838 | 3 |
| XGBoost (24) | 0.9810 | 0.9810 | 98.57% | 10,373 | 14.80% | 99.80% | 0.2577 | 8,838 | 3 |
| MLP (24) | 0.9622 | 0.9622 | 97.20% | 10,373 | 14.72% | 99.28% | 0.2564 | 8,846 | 11 |
| Random Forest (24) | 0.9456 | 0.9456 | 96.10% | 10,373 | 14.64% | 98.76% | 0.2551 | 8,854 | 19 |
| Decision Tree (24) | 0.8618 | 0.8307 | 90.64% | 10,174 | 14.79% | 97.85% | 0.2570 | 8,669 | 33 |
| AdaBoost (24) | 0.8455 | 0.8448 | 87.00% | 10,344 | 14.35% | 96.49% | 0.2498 | 8,860 | 54 |
| Logistic Regression (24) | 0.4467 | 0.4471 | 77.11% | 10,373 | 13.84% | 93.37% | 0.2411 | 8,937 | 102 |
| Linear SVM (24) | 0.4894 | 0.4898 | 76.46% | 10,373 | 13.64% | 92.00% | 0.2376 | 8,958 | 123 |
| LightGBM (73) | 0.9633 | 0.9633 | 96.75% | 10,373 | 14.63% | 98.70% | 0.2549 | 8,855 | 20 |
| CatBoost (59) | 0.9631 | 0.9631 | 97.14% | 12,967 | 11.85% | 99.87% | 0.2118 | 11,431 | 2 |


## Test ranking

| Model | PR-AUC | Average Precision | Precision@Top0.5% | Recall@Top0.5% | Precision@Top1% | Recall@Top1% |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| LightGBM (24) | 0.9673 | 0.9673 | 74.02% | 95.90% | 37.98% | 98.41% |
| CatBoost (24) | 0.9651 | 0.9651 | — | — | 37.84% | 98.04% |
| XGBoost (24) | 0.9618 | 0.9618 | — | — | 37.73% | 97.76% |
| MLP (24) | 0.9254 | 0.9255 | — | — | 37.15% | 96.27% |
| Random Forest (24) | 0.9179 | 0.9180 | — | — | 37.14% | 96.22% |
| Decision Tree (24) | 0.8141 | 0.7778 | — | — | 35.89% | 93.01% |
| AdaBoost (24) | 0.7942 | 0.7932 | — | — | 33.48% | 86.76% |
| Logistic Regression (24) | 0.3276 | 0.3278 | — | — | 30.80% | 79.81% |
| Linear SVM (24) | 0.3614 | 0.3617 | — | — | 30.14% | 78.09% |
| LightGBM (73) | 0.9323 | 0.9323 | — | — | 36.78% | 95.29% |
| CatBoost (59) | 0.9283 | 0.9283 | — | — | 37.12% | 96.18% |

Only the current LightGBM report contains the top-0.5% result. It is based on score rank and can include more cases than the validation-selected High cutoff. [LightGBM ranking evaluation](ml-evaluation.md)

## Test routing at each model's validation cutoffs

| Model | High precision | Medium + High reviews | Review rate | Review precision | Review recall | Review F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| LightGBM (24) | 99.35% | 18,252 | 3.28% | 11.69% | 99.49% | 0.2092 |
| CatBoost (24) | — | 18,323 | 3.30% | 11.61% | 99.21% | 0.2079 |
| XGBoost (24) | — | 19,132 | 3.44% | 11.12% | 99.16% | 0.1999 |
| MLP (24) | 97.02% | 18,345 | 3.30% | 11.50% | 98.32% | 0.2059 |
| Random Forest (24) | 94.32% | 18,922 | 3.40% | 11.15% | 98.37% | 0.2003 |
| Decision Tree (24) | 81.72% | 21,235 | 3.82% | 9.83% | 97.30% | 0.1785 |
| AdaBoost (24) | 80.20% | 19,983 | 3.60% | 10.24% | 95.38% | 0.1849 |
| Logistic Regression (24) | 44.85% | 17,539 | 3.16% | 11.08% | 90.58% | 0.1974 |
| Linear SVM (24) | 49.18% | 17,443 | 3.14% | 10.89% | 88.53% | 0.1939 |
| LightGBM (73) | — | 13,955 | 2.51% | 15.03% | 97.76% | 0.2605 |
| CatBoost (59) | — | 25,264 | 4.55% | 8.43% | 99.25% | 0.1554 |

| Model | Frauds caught | Frauds missed | False alerts | False alerts per 1,000 | Confusion matrix |
| --- | ---: | ---: | ---: | ---: | ---: |
| LightGBM (24) | 2,134 | 11 | 16,118 | 29.00 | `[[537456, 16118], [11, 2134]]` |
| CatBoost (24) | 2,128 | 17 | 16,195 | 29.14 | `[[537379, 16195], [17, 2128]]` |
| XGBoost (24) | 2,127 | 18 | 17,005 | 30.60 | `[[536569, 17005], [18, 2127]]` |
| MLP (24) | 2,109 | 36 | 16,236 | 29.22 | `[[537338, 16236], [36, 2109]]` |
| Random Forest (24) | 2,110 | 35 | 16,812 | 30.25 | `[[536762, 16812], [35, 2110]]` |
| Decision Tree (24) | 2,087 | 58 | 19,148 | 34.46 | `[[534426, 19148], [58, 2087]]` |
| AdaBoost (24) | 2,046 | 99 | 17,937 | 32.28 | `[[535637, 17937], [99, 2046]]` |
| Logistic Regression (24) | 1,943 | 202 | 15,596 | 28.06 | `[[537978, 15596], [202, 1943]]` |
| Linear SVM (24) | 1,899 | 246 | 15,544 | 27.97 | `[[538030, 15544], [246, 1899]]` |
| LightGBM (73) | 2,097 | 48 | 11,858 | 21.34 | `[[541716, 11858], [48, 2097]]` |
| CatBoost (59) | 2,129 | 16 | 23,135 | 41.63 | `[[530439, 23135], [16, 2129]]` |

The confusion matrix uses `[[TN, FP], [FN, TP]]` order. High volumes are listed in the per-tier table.

## Exactly 18,252 test reviews

| Model | Frauds caught | Frauds missed | Precision | Recall | Fraudulent amount | Fraudulent amount share |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| LightGBM (24) | 2,134 | 11 | 11.69% | 99.49% | $1,132,472.10 | 99.92% |
| CatBoost (24) | 2,128 | 17 | 11.66% | 99.21% | — | — |
| XGBoost (24) | 2,125 | 20 | 11.64% | 99.07% | — | — |
| MLP (24) | 2,109 | 36 | 11.55% | 98.32% | $1,129,878.19 | 99.70% |
| Random Forest (24) | 2,108 | 37 | 11.55% | 98.28% | $1,131,316.79 | 99.82% |
| Decision Tree (24) | 2,085 | 60 | 11.42% | 97.20% | $1,125,079.10 | 99.27% |
| AdaBoost (24) | 2,039 | 106 | 11.17% | 95.06% | $1,127,027.72 | 99.44% |
| Logistic Regression (24) | 1,948 | 197 | 10.67% | 90.82% | $1,109,852.83 | 97.93% |
| Linear SVM (24) | 1,904 | 241 | 10.43% | 88.76% | $1,103,279.75 | 97.35% |
| LightGBM (73) | 2,107 | 38 | 11.54% | 98.23% | — | — |
| CatBoost (59) | — | — | — | — | — | — |

At this workload, the 73-feature LightGBM caught 27 fewer frauds than the current 24-feature model. Its higher precision at its own cutoffs came with 4,297 fewer reviews and 37 more missed frauds. CatBoost with 24 features retained most of the PR-AUC improvement over the 59-feature CatBoost run, but LightGBM still caught six more frauds at equal review volume. [24-feature CatBoost notebook](../ml/notebooks/catboost-lightgbm-features.ipynb) · [24-feature XGBoost notebook](../ml/notebooks/xgboost-lightgbm-features.ipynb) · [73-feature LightGBM notebook](../ml/notebooks/lightgbm-73-features.ipynb)

## Test results by tier

Fraud rate is the precision obtained by evaluating one tier on its own. Low represents fraud missed by routing. Fraud count share in High is High recall. The last column applies to the two reviewed tiers.

| Model | Tier | Transactions | Volume share | Frauds | Fraudulent amount | Fraud rate / precision | Fraud count share | Fraudulent amount share | Legitimate alerts per fraud |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LightGBM (24) | Low | 537,467 | 96.72% | 11 | $852.58 | 0.0020% | 0.51% | 0.08% | — |
| LightGBM (24) | Medium | 16,553 | 2.98% | 446 | $154,183.57 | 2.6944% | 20.79% | 13.60% | 36.11 |
| LightGBM (24) | High | 1,699 | 0.31% | 1,688 | $978,288.53 | 99.3526% | 78.69% | 86.32% | 0.01 |
| CatBoost (24) | Low | 537,396 | 96.70% | 17 | — | 0.0032% | 0.79% | — | — |
| CatBoost (24) | Medium | 16,647 | 3.00% | — | — | — | — | — | — |
| CatBoost (24) | High | 1,676 | 0.30% | — | — | — | — | — | — |
| XGBoost (24) | Low | 536,587 | 96.56% | 18 | — | 0.0034% | 0.84% | — | — |
| XGBoost (24) | Medium | 17,434 | 3.14% | — | — | — | — | — | — |
| XGBoost (24) | High | 1,698 | 0.31% | — | — | — | — | — | — |
| MLP (24) | Low | 537,374 | 96.70% | 36 | $3,446.49 | 0.0067% | 1.68% | 0.30% | — |
| MLP (24) | Medium | 16,634 | 2.99% | 449 | $160,203.95 | 2.6993% | 20.93% | 14.14% | 36.05 |
| MLP (24) | High | 1,711 | 0.31% | 1,660 | $969,674.24 | 97.0193% | 77.39% | 85.56% | 0.03 |
| Random Forest (24) | Low | 536,797 | 96.60% | 35 | $1,893.53 | 0.0065% | 1.63% | 0.17% | — |
| Random Forest (24) | Medium | 17,197 | 3.09% | 483 | $133,619.42 | 2.8086% | 22.52% | 11.79% | 34.60 |
| Random Forest (24) | High | 1,725 | 0.31% | 1,627 | $997,811.73 | 94.3188% | 75.85% | 88.04% | 0.06 |
| Decision Tree (24) | Low | 534,484 | 96.18% | 58 | $8,030.34 | 0.0109% | 2.70% | 0.71% | — |
| Decision Tree (24) | Medium | 19,419 | 3.49% | 603 | $160,931.59 | 3.1052% | 28.11% | 14.20% | 31.20 |
| Decision Tree (24) | High | 1,816 | 0.33% | 1,484 | $964,362.75 | 81.7181% | 69.18% | 85.09% | 0.22 |
| AdaBoost (24) | Low | 535,736 | 96.40% | 99 | $5,733.19 | 0.0185% | 4.62% | 0.51% | — |
| AdaBoost (24) | Medium | 18,140 | 3.26% | 568 | $190,100.35 | 3.1312% | 26.48% | 16.77% | 30.94 |
| AdaBoost (24) | High | 1,843 | 0.33% | 1,478 | $937,491.14 | 80.1953% | 68.90% | 82.72% | 0.25 |
| Logistic Regression (24) | Low | 538,180 | 96.84% | 202 | $24,290.21 | 0.0375% | 9.42% | 2.14% | — |
| Logistic Regression (24) | Medium | 15,287 | 2.75% | 933 | $387,206.57 | 6.1032% | 43.50% | 34.17% | 15.38 |
| Logistic Regression (24) | High | 2,252 | 0.41% | 1,010 | $721,827.90 | 44.8490% | 47.09% | 63.69% | 1.23 |
| Linear SVM (24) | Low | 538,276 | 96.86% | 246 | $31,713.04 | 0.0457% | 11.47% | 2.80% | — |
| Linear SVM (24) | Medium | 15,255 | 2.75% | 823 | $365,481.47 | 5.3950% | 38.37% | 32.25% | 17.54 |
| Linear SVM (24) | High | 2,188 | 0.39% | 1,076 | $736,130.17 | 49.1773% | 50.16% | 64.95% | 1.03 |
| LightGBM (73) | Low | 541,764 | 97.49% | 48 | — | 0.0089% | 2.24% | — | — |
| LightGBM (73) | Medium | 12,283 | 2.21% | — | — | — | — | — | — |
| LightGBM (73) | High | 1,672 | 0.30% | — | — | — | — | — | — |
| CatBoost (59) | Low | 530,455 | 95.45% | 16 | — | 0.0030% | 0.75% | — | — |
| CatBoost (59) | Medium | 21,035 | 3.79% | — | — | — | — | — | — |
| CatBoost (59) | High | 4,229 | 0.76% | — | — | — | — | — | — |

The current LightGBM routed 1,688 frauds to High with 11 legitimate alerts. Medium added 446 frauds and 16,107 legitimate alerts. Random Forest routed more fraudulent transaction amount to High at its own cutoff ($997,811.73 versus $978,288.53), with 98 legitimate High alerts. LightGBM captured more fraudulent amount at equal total workload. [LightGBM tier report](lgbm_tier_metrics.csv)

## Runtime diagnostics

| Model | Selected fit, seconds | Test scoring, seconds |
| --- | ---: | ---: |
| LightGBM (24) | — | — |
| CatBoost (24) | — | — |
| XGBoost (24) | — | — |
| MLP (24) | 46.54 | 1.15 |
| Random Forest (24) | 29.88 | 1.36 |
| Decision Tree (24) | 31.25 | 0.54 |
| AdaBoost (24) | 212.01 | 2.97 |
| Logistic Regression (24) | 21.75 | 0.96 |
| Linear SVM (24) | 21.22 | 0.91 |
| LightGBM (73) | — | — |
| CatBoost (59) | — | — |

The six Kaggle reports time the selected fit and scoring on the feature matrix. These times exclude feature engineering and describe the recorded runtime. The earlier release and Colab reports used here do not provide comparable timings. The training notebooks now export the additional ranking, routing, and tier metrics. The tables use the results available from completed runs.

## Medium queue replay

This experiment compares the existing LightGBM ranking with a separate 24-feature Random Forest reranker. Both rank exactly the same Medium candidates. Every LightGBM High alert is kept. The full-test Random Forest above instead scores all transactions and sets its own cutoffs.

| Split | Daily Medium budget | Medium reviews | Medium frauds · LightGBM / Forest | Medium false alerts · LightGBM / Forest | Overall recall · LightGBM / Forest |
| --- | ---: | ---: | ---: | ---: | ---: |
| Validation | 50% | 4,514 | 243 / 235 | 4,271 / 4,279 | 99.61% / 99.09% |
| Validation | 75% | 6,763 | 247 / 242 | 6,516 / 6,521 | 99.87% / 99.54% |
| Validation | 80% | 7,220 | 248 / 244 | 6,972 / 6,976 | 99.93% / 99.67% |
| Validation | 100% | 9,077 | 249 / 249 | 8,828 / 8,828 | 100.00% / 100.00% |
| Test | 50% | 8,225 | 438 / 424 | 7,787 / 7,801 | 99.11% / 98.46% |
| Test | 75% | 12,339 | 442 / 438 | 11,897 / 11,901 | 99.30% / 99.11% |
| Test | 80% | 13,167 | 443 / 441 | 12,724 / 12,726 | 99.35% / 99.25% |
| Test | 100% | 16,553 | 446 / 446 | 16,107 / 16,107 | 99.49% / 99.49% |

At half of the daily Medium review budget, LightGBM produced 8,320 fewer false Medium alerts than full review and missed eight additional frauds. The replay estimates the effect of reducing the review budget on Sparkov. Cases reviewed later would still consume analyst time.
