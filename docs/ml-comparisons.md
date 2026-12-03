# Fraud scoring model comparisons

LightGBM with 24 features remains the final model. On the Sparkov test, it had the highest PR-AUC (0.9673) and caught the most frauds at 18,252 reviews (2,134 of 2,145, six more than the next model). It also had the highest High-tier precision (99.35%). CatBoost with 24 features led at the tighter top-0.5% budget and captured the most fraudulent transaction amount at 18,252 reviews.

## Evaluation protocol

The chronological Sparkov split contains 1,037,340 training transactions, 259,335 validation transactions, and 555,719 later test transactions. The test includes 2,145 labeled frauds (0.386%) totaling $1,133,324.68. Card history starts empty in each split. The nine 24-feature configurations share the same inputs. [Metric definitions](ml-metrics.md) · [24-feature reference](ml-features-lightgbm-24.md) · [59-feature reference](ml-features-catboost-59.md)

The ten Kaggle exports use the `fraudtriage-sparkov-kaggle-v2` schema and matching train and test file hashes. The 73-feature LightGBM ZIP contains an empty folder. The 73-feature row comes from a local run of the committed notebook, using the same data hashes and report schema.

CatBoost (59) targeted 5% of validation transactions for combined review and 1% for High. All other models targeted 4% and 0.5%. The validation cutoffs were frozen for test, so review volumes vary. Fixed budgets give every model the same workload and break score ties by stable transaction order. Decision Tree and AdaBoost had ties at all three test ranking boundaries. Sparkov has already informed model selection.

## Validation results

| Model | PR-AUC | Average precision | Recall@Top1% | Reviews | Review precision | Review recall | Review F1 | False alerts | Frauds missed |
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

The top 0.5% contains 2,779 transactions and the top 1% contains 5,558.

| Model | PR-AUC | Average precision | Precision@Top0.5% | Recall@Top0.5% | Precision@Top1% | Recall@Top1% |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| LightGBM (24) | 0.9673 | 0.9673 | 74.02% | 95.90% | 37.98% | 98.41% |
| CatBoost (24) | 0.9651 | 0.9651 | 74.20% | 96.13% | 37.84% | 98.04% |
| XGBoost (24) | 0.9618 | 0.9618 | 73.80% | 95.62% | 37.73% | 97.76% |
| MLP (24) | 0.9254 | 0.9255 | 71.25% | 92.31% | 37.15% | 96.27% |
| Random Forest (24) | 0.9179 | 0.9180 | 70.17% | 90.91% | 37.14% | 96.22% |
| Decision Tree (24) | 0.8141 | 0.7778 | 59.95% | 77.67% | 35.89% | 93.01% |
| AdaBoost (24) | 0.7942 | 0.7932 | 60.20% | 78.00% | 33.48% | 86.76% |
| Logistic Regression (24) | 0.3276 | 0.3278 | 43.47% | 56.32% | 30.80% | 79.81% |
| Linear SVM (24) | 0.3614 | 0.3617 | 46.20% | 59.86% | 30.14% | 78.09% |
| LightGBM (73) | 0.9323 | 0.9323 | 70.92% | 91.89% | 36.78% | 95.29% |
| CatBoost (59) | 0.9283 | 0.9283 | 70.49% | 91.33% | 37.12% | 96.18% |

CatBoost (24) found 2,062 frauds in the top 0.5%, five more than LightGBM (24). At the top 1%, LightGBM led with 2,111 frauds, eight more than CatBoost (24).

## Test routing at validation cutoffs

| Model | High reviews | High precision | High recall | Medium + High reviews | Review rate | Review precision | Review recall | Review F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LightGBM (24) | 1,699 | 99.35% | 78.69% | 18,252 | 3.28% | 11.69% | 99.49% | 0.2092 |
| CatBoost (24) | 1,676 | 99.16% | 77.48% | 18,323 | 3.30% | 11.61% | 99.21% | 0.2079 |
| XGBoost (24) | 1,698 | 98.94% | 78.32% | 19,132 | 3.44% | 11.12% | 99.16% | 0.1999 |
| MLP (24) | 1,711 | 97.02% | 77.39% | 18,345 | 3.30% | 11.50% | 98.32% | 0.2059 |
| Random Forest (24) | 1,725 | 94.32% | 75.85% | 18,922 | 3.40% | 11.15% | 98.37% | 0.2003 |
| Decision Tree (24) | 1,816 | 81.72% | 69.18% | 21,235 | 3.82% | 9.83% | 97.30% | 0.1785 |
| AdaBoost (24) | 1,843 | 80.20% | 68.90% | 19,983 | 3.60% | 10.24% | 95.38% | 0.1849 |
| Logistic Regression (24) | 2,252 | 44.85% | 47.09% | 17,539 | 3.16% | 11.08% | 90.58% | 0.1974 |
| Linear SVM (24) | 2,188 | 49.18% | 50.16% | 17,443 | 3.14% | 10.89% | 88.53% | 0.1939 |
| LightGBM (73) | 1,672 | 98.21% | 76.55% | 13,955 | 2.51% | 15.03% | 97.76% | 0.2605 |
| CatBoost (59) | 4,229 | 48.07% | 94.78% | 25,264 | 4.55% | 8.43% | 99.25% | 0.1554 |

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

The confusion matrix uses `[[TN, FP], [FN, TP]]` order. LightGBM (24) routed 1,688 frauds and 11 legitimate transactions to High. Medium added 446 frauds and 16,107 legitimate alerts.

## Exactly 18,252 test reviews

| Model | Frauds caught | Frauds missed | Precision | Recall | Fraudulent amount | Fraudulent amount share |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| LightGBM (24) | 2,134 | 11 | 11.69% | 99.49% | $1,132,472.10 | 99.92% |
| CatBoost (24) | 2,128 | 17 | 11.66% | 99.21% | $1,132,714.94 | 99.95% |
| XGBoost (24) | 2,125 | 20 | 11.64% | 99.07% | $1,132,110.01 | 99.89% |
| MLP (24) | 2,109 | 36 | 11.55% | 98.32% | $1,129,878.19 | 99.70% |
| Random Forest (24) | 2,108 | 37 | 11.55% | 98.28% | $1,131,316.79 | 99.82% |
| Decision Tree (24) | 2,085 | 60 | 11.42% | 97.20% | $1,125,079.10 | 99.27% |
| AdaBoost (24) | 2,039 | 106 | 11.17% | 95.06% | $1,127,027.72 | 99.44% |
| Logistic Regression (24) | 1,948 | 197 | 10.67% | 90.82% | $1,109,852.83 | 97.93% |
| Linear SVM (24) | 1,904 | 241 | 10.43% | 88.76% | $1,103,279.75 | 97.35% |
| LightGBM (73) | 2,107 | 38 | 11.54% | 98.23% | $1,128,276.49 | 99.55% |
| CatBoost (59) | 2,123 | 22 | 11.63% | 98.97% | $1,132,533.95 | 99.93% |

At equal workload, CatBoost (24) captured $242.84 more fraudulent transaction amount than LightGBM (24) and found six fewer frauds. These amounts are the face value of labeled transactions. Among the six challengers, MLP found the most frauds and Random Forest captured the most fraudulent amount.

## Test results by tier

Fraud rate equals precision within a single tier. Fraud in Low is missed. High's share of all fraud cases is its recall.

| Model | Tier | Transactions | Volume share | Frauds | Fraudulent amount | Fraud rate / precision | Fraud count share | Fraudulent amount share | Legitimate alerts per fraud |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LightGBM (24) | Low | 537,467 | 96.72% | 11 | $852.58 | 0.0020% | 0.51% | 0.08% | — |
| LightGBM (24) | Medium | 16,553 | 2.98% | 446 | $154,183.57 | 2.6944% | 20.79% | 13.60% | 36.11 |
| LightGBM (24) | High | 1,699 | 0.31% | 1,688 | $978,288.53 | 99.3526% | 78.69% | 86.32% | 0.01 |
| CatBoost (24) | Low | 537,396 | 96.70% | 17 | $609.74 | 0.0032% | 0.79% | 0.05% | — |
| CatBoost (24) | Medium | 16,647 | 3.00% | 466 | $138,922.23 | 2.7993% | 21.72% | 12.26% | 34.72 |
| CatBoost (24) | High | 1,676 | 0.30% | 1,662 | $993,792.71 | 99.1647% | 77.48% | 87.69% | 0.01 |
| XGBoost (24) | Low | 536,587 | 96.56% | 18 | $1,170.63 | 0.0034% | 0.84% | 0.10% | — |
| XGBoost (24) | Medium | 17,434 | 3.14% | 447 | $156,306.80 | 2.5640% | 20.84% | 13.79% | 38.00 |
| XGBoost (24) | High | 1,698 | 0.31% | 1,680 | $975,847.25 | 98.9399% | 78.32% | 86.10% | 0.01 |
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
| LightGBM (73) | Low | 541,764 | 97.49% | 48 | $7,510.81 | 0.0089% | 2.24% | 0.66% | — |
| LightGBM (73) | Medium | 12,283 | 2.21% | 455 | $170,997.90 | 3.7043% | 21.21% | 15.09% | 26.00 |
| LightGBM (73) | High | 1,672 | 0.30% | 1,642 | $954,815.97 | 98.2057% | 76.55% | 84.25% | 0.02 |
| CatBoost (59) | Low | 530,455 | 95.45% | 16 | $622.55 | 0.0030% | 0.75% | 0.05% | — |
| CatBoost (59) | Medium | 21,035 | 3.79% | 96 | $9,686.08 | 0.4564% | 4.48% | 0.85% | 218.11 |
| CatBoost (59) | High | 4,229 | 0.76% | 2,033 | $1,123,016.05 | 48.0728% | 94.78% | 99.09% | 1.08 |

CatBoost (59) captured 99.09% of fraudulent transaction amount in High at 48.07% High precision. Its 4,229 High reviews were over twice LightGBM's 1,699. Read tier results alongside queue size when judging review workload.

## Run details

Fit and test scoring times exclude feature engineering and file I/O. Hardware and library versions affect these recorded timings.

| Model | Library version | Selected config / tried | Medium cutoff | High cutoff | Fit seconds | Test scoring seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| LightGBM (24) | 4.6.0 | 1 / 1 | 5.8349033e-06 | 0.9867207 | 88.28 | 16.76 |
| CatBoost (24) | 1.2.10 | 1 / 1 | 0.012818461 | 0.99610384 | 528.59 | 2.97 |
| XGBoost (24) | 3.4.1 | 1 / 1 | 0.00011540088 | 0.93388283 | 71.34 | 15.55 |
| MLP (24) | 1.6.1 | 1 / 3 | 0.00088526175 | 0.97327222 | 45.00 | 1.31 |
| Random Forest (24) | 1.6.1 | 2 / 3 | 0.065100945 | 0.7262007 | 28.07 | 1.43 |
| Decision Tree (24) | 1.6.1 | 1 / 3 | 0.033447483 | 0.98006794 | 27.40 | 0.71 |
| AdaBoost (24) | 1.6.1 | 2 / 2 | 0.019021555 | 0.91880836 | 179.00 | 2.85 |
| Logistic Regression (24) | 1.6.1 | 3 / 3 | -1.0530132 | 5.1849733 | 19.44 | 0.88 |
| Linear SVM (24) | 1.6.1 | 3 / 3 | -0.13347878 | 1.250944 | 23.08 | 0.88 |
| LightGBM (73) | 4.6.0 | 1 / 1 | 3.2243466e-05 | 0.95805867 | 36.31 | 7.38 |
| CatBoost (59) | 1.2.10 | 1 / 1 | 0.026607503 | 0.43486074 | 785.99 | 5.16 |

## LightGBM training and test curves

The 24-feature LightGBM selected boosting round 600. The last recorded training AP was 1.0000 and validation AP was 0.9834. Test AP was 0.9673.

The extracted files under `artifacts/lightgbm-24/` include `training_curve.png`, `test_precision_recall.png`, `test_review_budget.png`, and `training_history.csv`.

## Effect of adding the 49 features

At 18,252 reviews, LightGBM (73) found 2,107 frauds, 27 fewer than LightGBM (24). At its own cutoffs it achieved 15.03% precision with 13,955 reviews and 48 missed frauds. The smaller queue helps explain why precision at these cutoffs gives a different comparison from precision at equal workload.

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
