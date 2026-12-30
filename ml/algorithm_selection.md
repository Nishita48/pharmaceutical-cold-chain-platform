
# Future Temperature-Breach Prediction — Algorithm Selection

## 1. Objective

The objective is to develop a machine learning model that predicts whether a pharmaceutical shipment will experience a temperature breach within the next 30 minutes.

The prediction will use the current sensor reading and information available up to the prediction time.

The model will support early identification of shipments that may violate their medicine-specific permitted temperature ranges.

## 2. Prediction Target

The target variable is:

`future_temperature_breach`

Target definitions:

- 0: No temperature breach occurs in the next 30 minutes.
- 1: At least one temperature breach occurs in the next 30 minutes.

The prediction horizon is 30 minutes, using six future readings collected at five-minute intervals.

## 3. Dataset Overview

The synthetic dataset contains:

| Metric | Value |
|---|---:|
| Total shipments | 100 |
| Total labelled readings | 28,200 |
| Prediction horizon | 30 minutes |
| Positive labels | 772 |
| Negative labels | 27,428 |
| Positive class percentage | 2.74% |
| Negative class percentage | 97.26% |

The dataset is imbalanced because temperature breaches occur less frequently than normal readings.

## 4. Candidate Algorithms

Three classification algorithms will be evaluated.

### 4.1 Logistic Regression

Logistic Regression will be used as the baseline classification algorithm.

Reasons for selection:

- Simple and computationally efficient.
- Provides probability estimates.
- Supports class weighting to address class imbalance.
- Provides interpretable feature coefficients.

Limitations:

- Assumes a linear relationship between features and the log-odds of the target.
- May not capture complex nonlinear temperature patterns.

### 4.2 Random Forest Classifier

Random Forest will be evaluated as a nonlinear classification algorithm.

Reasons for selection:

- Captures nonlinear relationships.
- Handles interactions between input features.
- Supports class weighting.
- Provides feature importance estimates.
- Does not require feature scaling.

Limitations:

- Can be computationally more expensive than Logistic Regression.
- May overfit if not properly tuned.
- Probability estimates may require calibration.

### 4.3 Gradient Boosting Classifier

Gradient Boosting will be evaluated as another nonlinear classification algorithm.

Reasons for selection:

- Builds an ensemble of sequential decision trees.
- Can capture complex relationships between sensor measurements.
- Can provide strong classification performance on structured tabular data.
- Supports probability-based predictions.

Limitations:

- Requires careful hyperparameter tuning.
- Can overfit if model complexity is not controlled.
- Class imbalance must be addressed through appropriate sample weighting or threshold selection.

## 5. Feature Selection Considerations

Potential model inputs include:

- Current temperature.
- Humidity percentage.
- Latitude.
- Longitude.
- Medicine-specific minimum temperature.
- Medicine-specific maximum temperature.
- Time-based features.
- Temperature trend and historical rolling features, when available.

The following fields must not be used as model inputs:

- `future_temperature_breach`: prediction target.
- `temperature_scenario`: synthetic simulation metadata.
- `current_temperature_breach`: excluded from the initial forecasting comparison to keep the model focused on predicting future breaches rather than detecting an existing breach.
- Shipment identifiers and other identifiers that could create memorization or leakage.

All engineered features must use information available at or before the prediction time.

## 6. Model Evaluation Strategy

The dataset is imbalanced, with only 2.74% positive labels.

Therefore, accuracy alone will not be used to select the best model.

The following metrics will be evaluated:

### Precision

Measures how many predicted breaches were actual breaches.

### Recall

Measures how many actual future breaches were successfully identified.

### F1-score

Balances precision and recall.

### PR-AUC

Measures the model's ability to distinguish positive cases under class imbalance.

### Confusion Matrix

Used to inspect:

- True positives.
- True negatives.
- False positives.
- False negatives.

False negatives are particularly important because they represent future breaches that the system failed to warn about.

## 7. Validation Strategy

Randomly splitting individual readings could place readings from the same shipment in both training and testing datasets.

This could cause data leakage and produce overly optimistic results.

Therefore:

- Use shipment-grouped training and testing splits.
- Keep all readings from a shipment within one partition.
- Preserve chronological ordering when creating validation windows.
- Evaluate the model on shipments not used for training.
- Tune classification thresholds using training or validation data, not the final test set.

## 8. Initial Algorithm Selection

The following algorithms will be implemented and compared:

1. Logistic Regression — baseline.
2. Random Forest — nonlinear ensemble.
3. Gradient Boosting — boosted tree ensemble.

No algorithm will be declared the final winner before evaluating all candidates using the same validation strategy and metrics.

## 9. Synthetic Data Limitation

The current dataset is synthetically generated and is intended for developing and testing the ML pipeline.

Its results cannot independently establish production-level predictive performance.

Further validation using representative real-world pharmaceutical shipment data will be required before production deployment.

## 10. Expected Outcome

The outcome of this task is a documented algorithm selection strategy.

The next implementation stages will:

1. Prepare forecasting features.
2. Implement the model training pipeline.
3. Train and compare candidate algorithms.
4. Evaluate model predictions.
5. Select and save the best validated model.
