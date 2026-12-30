
# Future Temperature-Breach Model Evaluation

## 1. Objective

The objective of this evaluation is to assess the performance of the machine learning model developed to predict potential pharmaceutical shipment temperature breaches within the next 30 minutes.

The evaluation covers model comparison, independent test performance, confusion matrix analysis, and investigation of false-negative predictions.

## 2. Model Comparison

Three machine learning algorithms were evaluated:

- Logistic Regression
- Random Forest
- Gradient Boosting

The algorithms were compared using a shipment-grouped validation dataset.

| Model | PR-AUC | Precision | Recall | F1-score |
|---|---:|---:|---:|---:|
| Logistic Regression | 0.3143 | 0.3451 | 0.5065 | 0.4105 |
| Random Forest | 0.9129 | 0.9000 | 0.9351 | 0.9172 |
| Gradient Boosting | 0.8955 | 0.8765 | 0.9221 | 0.8987 |

Random Forest achieved the strongest overall validation performance and was selected for final training.

## 3. Independent Test Evaluation

The selected Random Forest model was evaluated using a separate test dataset containing 20 shipments and 5,640 sensor readings.

The prediction threshold selected during validation was 0.43.

### Evaluation Metrics

| Metric | Result |
|---|---:|
| Accuracy | 99.75% |
| Precision | 96.32% |
| Recall | 93.57% |
| F1-score | 94.93% |
| PR-AUC | 0.9739 |

The results indicate that the model performed well at identifying future temperature breaches in the synthetic test dataset.

## 4. Confusion Matrix

| Actual / Predicted | No Breach | Breach |
|---|---:|---:|
| No Breach | 5,495 | 5 |
| Breach | 9 | 131 |

Interpretation:

- True Negatives: 5,495
- False Positives: 5
- False Negatives: 9
- True Positives: 131

The model correctly identified 131 of the 140 actual future breaches.

## 5. False-Negative Analysis

A false negative occurs when an actual future temperature breach is incorrectly predicted as no breach.

Nine false-negative predictions were identified and investigated.

All nine readings had current temperatures within the permitted medicine storage range of 2°C to 8°C.

The next six sensor readings after each missed prediction were examined to investigate the temperature behaviour during the 30-minute prediction horizon.

### Observations

- Gradual warming: Shipment SHP013 experienced an increase in temperature that eventually crossed the upper permitted limit.
- Gradual cooling: Shipments SHP031, SHP045 and SHP078 experienced decreasing temperatures that crossed the lower permitted limit.
- Near-limit warming: Shipment SHP091 approached the upper temperature limit before exceeding it.

The analysis identified 16 out-of-range rows across the 54 inspected future readings. These include repeated observations because prediction windows overlap. There were nine distinct breached sensor readings in these windows.

The findings suggest that gradual temperature transitions were challenging for the model to anticipate in some cases.

## 6. Limitations

- The model was developed and evaluated using synthetic shipment sensor data.
- Synthetic temperature patterns may not represent all real-world cold-chain conditions.
- The model requires validation using actual pharmaceutical shipment data.
- Further testing is required across different temperature excursions, routes and shipment conditions.
- The selected prediction threshold may need adjustment based on operational safety requirements.

## 7. Conclusion

Random Forest was selected after comparison with Logistic Regression and Gradient Boosting.

The selected model achieved strong performance on the independent synthetic test dataset and successfully identified most future temperature breaches.

False-negative investigation highlighted cases involving gradual warming and cooling that require further attention.

The model provides a foundation for future temperature-breach prediction within the pharmaceutical cold-chain monitoring platform. However, real-world validation is necessary before operational deployment.
