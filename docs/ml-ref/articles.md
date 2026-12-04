# Machine learning for financial fraud detection

Papers are listed by publication date, newest first. Each entry includes a paraphrased abstract and a link to the published paper.

## 1. A Systematic Evaluation of Synthetic vs Real-World Data for Machine Learning: A Multi-Model Performance Analysis

**Published November 26, 2026** · Journal of King Abdulaziz University: Computing and Information Technology Sciences

The authors compare logistic regression, random forest, XGBoost, support vector machines, and a multilayer perceptron on two credit-card transaction datasets and their synthetic counterparts. Training on balanced synthetic data substantially improved fraud-detection F1 on the severely imbalanced dataset. On the balanced dataset, models trained on synthetic and real data achieved similar results. The authors attribute the gains on the first dataset to class balancing and identify synthetic training data as an option when access to labeled transactions is restricted.

[Published paper and original abstract](https://kauj.researchcommons.org/jcits/vol15/iss2/7/)

## 2. An attribute-augmented spectral-temporal graph-contextual transformer for fraud and anomaly detection in financial networks

**Published November 24, 2026** · Scientific Reports

The authors model relationships among users, devices, and transactions with a graph transformer that uses attributes, timing, and information from several hops in the network to classify suspicious transactions. On a financial transaction dataset, the model achieved an AUC of 0.756 and a 26.8% relative improvement in precision among the top 5,000 predictions over the LightGBM baseline. The paper also presents visualizations for examining high-risk connections and supporting audits.

[Published paper and original abstract](https://www.nature.com/articles/s41598-026-59422-w)

## 3. Can Large Language Models Tune Fraud Detection Models? Evidence from Three Public Fraud Datasets

**Published November 23, 2026** · Machine Learning and Knowledge Extraction

This preregistered study compares LLM-guided hyperparameter tuning with random search and Bayesian optimization for XGBoost and LightGBM. The authors tested the resulting models on later data from three public fraud benchmarks. After 10 trials, the LLM came close to the precision–recall AUC reached by Bayesian optimization after 40 trials on two benchmarks and fell behind on the third. The results suggest that LLMs can help start a tuning search, with benefits that vary by dataset.

[Published paper and original abstract](https://www.mdpi.com/2504-4990/8/12/396)

## 4. Temporal Graph Transformers with Multi-View Contrastive Pre-Training for Cross-Domain Fraud Detection

**Published November 20, 2026** · Computers, Materials & Continua

The authors turn transaction streams into time-aware graphs and train a graph transformer using self-supervised contrastive learning before fine-tuning it on a small labeled set. They compare it with nine baselines on CreditCard, PaySim, and Elliptic Bitcoin, reporting precision–recall AUCs of 0.75, 0.58, and 0.56, respectively. When alerts were limited to 0.1% of transactions, the model caught 75.3% of fraud cases on CreditCard and 68.4% on PaySim.

[Published paper and original abstract](https://www.techscience.com/cmc/online/detail/29149)

## 5. Credit card fraud detection through feature reduction and stacking under class imbalance

**Published November 17, 2026** · Discover Artificial Intelligence

The study evaluates whether a credit-card fraud detector can stay competitive with fewer inputs. The authors select 12 of 30 features using mutual information, undersample legitimate transactions for training, and combine a multilayer perceptron with a random forest in a stacking ensemble. They tune the decision threshold using the precision–recall curve. Compared with a published hybrid baseline, the resulting pipeline used 60% fewer features and improved recall, with lower precision and F1.

[Published paper and original abstract](https://link.springer.com/article/10.1007/s44163-026-02732-9)

## 6. A systematic review of transparent artificial intelligence models for credit card fraud detection

**Published November 17, 2026** · Frontiers in Artificial Intelligence

The authors review 45 papers from 2016 through 2026, including 39 primary studies, to examine detection performance, explainability, fairness, and auditability. Ensemble and deep learning methods show strong results on common benchmarks, but evidence about which approaches to class imbalance work best and how well results generalize is mixed. Formal fairness analysis remains uncommon. The authors propose a conceptual framework that combines fraud detection with adaptive imbalance handling, explanations, and fairness audits. The framework awaits empirical validation.

[Published paper and original abstract](https://www.frontiersin.org/journals/artificial-intelligence/articles/10.3389/frai.2026.1943922/full)

## 7. A Standardized Training and Evaluation Protocol for Sequential Fraud Detection

**Published November 13, 2026** · ACM International Conference on AI in Finance

This position paper examines why published results for sequential fraud detection are hard to compare. It identifies three recurring problems: inconsistent or unsuitable public datasets, different ways of building transaction sequences and assigning delayed labels, and evaluation methods that inadequately reflect how rare fraud is. The authors audit representative studies and report that they could not establish that any single study addressed all three problems. They propose a shared training and evaluation protocol to improve comparability.

[Published paper and original abstract](https://doi.org/10.1145/3858063.3858860)
