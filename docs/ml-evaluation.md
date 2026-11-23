# ML model and routing

## Active configuration

The main training pipeline uses one 24-feature LightGBM model with fixed parameters. It does not run Optuna. The selected model is trained on a chronological 80/20 split; all history features use earlier transactions only.

Routing cutoffs come from validation capacity: **High is the top 0.5%**, while **Medium+High together are about 4%**. The persisted thresholds are `[5.834903326462805e-06, 0.9867206976323646]` in `[medium, high]` order. Thresholds stay fixed during test and online scoring.

## Recorded Sparkov benchmark

The known test CSV contains 555,719 transactions and 2,145 frauds. At the validation-selected 4% review cutoff, the test routed 18,252 transactions (3.28%), caught 2,134 frauds and missed 11. Test precision for routed cases was 11.69%, recall was 99.49%. High routed 1,699 transactions (0.31%) on this test; live volume can differ from validation capacity as the score distribution shifts.

The fixed High cutoff caught 1,688 of the 2,145 frauds. High precision was **99.35%** and High recall was **78.69%**. The ranking table below uses a fixed fraction of test rows.

| Ranking capacity | Precision | Recall |
| --- | ---: | ---: |
| Top 0.5% | 74.02% | 95.90% |
| Top 1% | 37.98% | 98.41% |

PR-AUC (trapezoidal) is 0.96730; Average Precision is 0.96730. This test has been inspected during model selection and is not an independent estimate of future performance.

## Training and artifacts

```powershell
.venv/Scripts/python.exe -u ml/train.py
```

The fixed LightGBM parameters are in `ml/fraud_ml/pipeline.py`. Validation selects the tree count by early stopping and sets both capacity cutoffs. The active artifact is `artifacts/model.joblib` and its checksum is `artifacts/model.joblib.sha256`. Cloud training calls the same command in `deploy/ml_job.py`.

The selected benchmark artifact was trained from the training partition, has 600 trees, and is saved with model and routing versions in its metadata. It has not been deployed. Evaluate a fresh later time period and verify online feature parity before a production release.
