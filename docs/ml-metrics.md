# Fraud model performance metrics

FraudTriage evaluates how well a model ranks fraudulent transactions and how much fraud it detects at a specified review workload. The Sparkov test set contains 555,719 transactions and 2,145 labeled frauds. [Model comparisons](ml-comparisons.md)

## Ranking and fixed review workload

| Metric | How it is measured | What it indicates |
| --- | --- | --- |
| PR-AUC | Trapezoidal area under the precision–recall curve. | How well the model ranks fraud across score cutoffs. Higher is better. |
| Average Precision (AP) | Average of precision along the ranked list, weighted by each increase in recall. | How consistently fraud appears near the top of the ranking as more transactions are selected. Higher is better. |
| Precision@Top0.5% | Frauds among the highest-scored 0.5% divided by the number reviewed. | Fraud yield in a smaller priority queue. |
| Recall@Top0.5% | Frauds among the highest-scored 0.5% divided by all test frauds. | Fraud coverage in that smaller queue. |
| Precision@Top1% | Frauds among the highest-scored 1% divided by the number reviewed. | The fraud yield in the first 1% of reviews. Higher means more of those reviews are genuine frauds. |
| Recall@Top1% | Frauds among the highest-scored 1% divided by all test frauds. | How much fraud can be detected with that small review budget. Higher is better. |
| Frauds caught at a fixed budget | Count labeled frauds among the highest-scored transactions up to the review budget. | How many frauds the model finds for the same analyst workload. This is the primary comparison metric. |
| Frauds missed at a fixed budget | All test frauds minus the frauds caught at the fixed budget. | How much fraud falls outside the review budget. Lower is better. |
| Precision at a fixed budget | Frauds caught divided by the fixed number of reviews. | The fraud yield when each model gets the same number of reviews. |
| Recall at a fixed budget | Frauds caught divided by all test frauds. | The share of test fraud found at the same review workload. |
| Fraudulent amount captured at a fixed budget | Sum of the transaction amounts for labeled frauds within the fixed budget. Divide by total fraudulent transaction amount to get the share captured. | Whether the model prioritizes higher-value fraud. This measures transaction amount at risk. |

Ranking budgets round up to whole transactions. On the Sparkov test, the top 0.5% contains **2,779 transactions**, the top 1% contains **5,558**, and the matched workload is **18,252 reviews**. A tie at a rank boundary is broken by transaction order.

## Routing at validation-selected cutoffs

| Metric | How it is measured | What it indicates |
| --- | --- | --- |
| High precision | Frauds routed to High divided by all High transactions. | How reliable High alerts are at the model's High cutoff. Read it alongside the High queue size. |
| High and Medium + High queue sizes | Count transactions in High and count transactions in Medium plus High. Divide the combined count by the number of test transactions for the review rate. | Actual review workload at frozen cutoffs. |
| Medium + High precision | Frauds routed to Medium or High divided by all transactions in those tiers. | The share of the review queue that is genuine fraud. Higher means fewer false alerts per review. |
| Medium + High recall | Frauds routed to Medium or High divided by all test frauds. | How much fraud the routing policy sends to review. Higher means fewer frauds remain in Low. |
| Medium + High F1 | Harmonic mean of Medium + High precision and recall. | How well the review cutoff balances fraud yield and coverage. Higher is better. |
| Frauds caught and missed | Caught is the fraud count in Medium + High. Missed is the fraud count in Low. | The count behind review recall. |
| False alerts and false alerts per 1,000 transactions | Count legitimate transactions routed to Medium + High. Multiply by 1,000 and divide by all test transactions to get the normalized burden. | How much analyst work comes from legitimate transactions. |
| Confusion matrix | Counts of true negatives, false positives, false negatives, and true positives in `[[TN, FP], [FN, TP]]` order. Medium and High count as positive predictions. | The raw outcomes behind precision and recall, including legitimate transactions sent to review and frauds left in Low. |

Cutoffs are chosen on validation and applied unchanged on test, so actual queue sizes can differ by model. Precision is undefined for an empty queue.

## Per-tier metrics

Calculate each metric separately for Low, Medium, and High. Under the routing policy, fraud in Low is missed and fraud in Medium or High is sent to review.

| Metric | How it is measured | What it indicates |
| --- | --- | --- |
| Transaction count and volume share | Count all transactions in the tier, then divide by all test transactions for the share. | How much traffic enters each tier. |
| Fraud count and fraudulent amount | Count labeled frauds in the tier and sum their transaction amounts. | How many frauds and how much transaction amount sit in each tier. |
| Fraud rate and tier precision | Divide the fraud count by all transactions in the tier. The same formula gives precision when that tier is evaluated on its own. | How concentrated fraud is in each tier. |
| Fraud count share | Divide the tier's fraud count by all test frauds. | High's share is High recall. Low's share measures the proportion of frauds missed. |
| Fraudulent amount share | Divide the tier's fraudulent amount by total fraudulent transaction amount. | How much of the fraud amount sits in each tier. |
| Legitimate alerts per fraud found | Within Medium or High, divide legitimate transactions by fraud count. | How many legitimate alerts analysts see for each fraud in a queue. |

Shares with a zero denominator are undefined. Fraudulent amount is the face value of labeled fraudulent transactions.

## Experiment diagnostics

| Metric | How it is measured | What it indicates |
| --- | --- | --- |
| Reduced daily Medium budget | Keep all High reviews and select the same number of Medium candidates each day for each ranking. Calculate the daily count by rounding down the chosen share of that day's Medium queue. | Compare Medium rankers at equal analyst workload using Medium frauds caught, Medium false alerts, and overall recall. |
| Fit time | Wall-clock seconds spent fitting the selected model, including preprocessing fitted within its pipeline. | Training cost for the recorded run and hardware. |
| Scoring time | Wall-clock seconds to score the test feature matrix, including the fitted pipeline's prediction-time transformations. | Inference cost on the recorded runtime. Feature calculation and file I/O are outside this timer. |
