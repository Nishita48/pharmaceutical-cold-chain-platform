
import json
from pathlib import Path

import joblib
import pandas as pd

from sklearn.metrics import (
    average_precision_score,
    precision_score,
    recall_score,
    f1_score,
    accuracy_score,
    confusion_matrix,
    classification_report,
)


PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = PROJECT_ROOT / "ml" / "datasets" / "prepared_future"
MODEL_DIR = PROJECT_ROOT / "ml" / "models"
REPORT_DIR = PROJECT_ROOT / "ml" / "reports"

MODEL_FILE = MODEL_DIR / "future_breach_random_forest.joblib"
METADATA_FILE = MODEL_DIR / "future_breach_random_forest_metadata.json"

X_TEST_FILE = DATA_DIR / "X_test.csv"
Y_TEST_FILE = DATA_DIR / "y_test.csv"
GROUPS_TEST_FILE = DATA_DIR / "groups_test.csv"

PREDICTIONS_FILE = REPORT_DIR / "future_breach_predictions.csv"
METRICS_FILE = REPORT_DIR / "future_breach_test_metrics.json"


def load_model_and_metadata():
    print("Loading trained model and metadata...")

    if not MODEL_FILE.exists():
        raise FileNotFoundError(f"Model not found: {MODEL_FILE}")

    if not METADATA_FILE.exists():
        raise FileNotFoundError(f"Metadata not found: {METADATA_FILE}")

    model = joblib.load(MODEL_FILE)

    with open(METADATA_FILE, "r", encoding="utf-8") as file:
        metadata = json.load(file)

    threshold = metadata["prediction_threshold"]

    print(f"Model loaded: {metadata['model_name']}")
    print(f"Prediction threshold: {threshold}")

    return model, metadata, threshold


def load_test_data(expected_features):
    print("\nLoading untouched test dataset...")

    X_test = pd.read_csv(X_TEST_FILE)
    y_test = pd.read_csv(Y_TEST_FILE).squeeze("columns")
    groups_test = pd.read_csv(GROUPS_TEST_FILE).squeeze("columns")

    if not (len(X_test) == len(y_test) == len(groups_test)):
        raise ValueError("Test features, targets and groups have different lengths.")

    if X_test.isnull().any().any():
        raise ValueError("Test features contain missing values.")

    if list(X_test.columns) != expected_features:
        raise ValueError(
            "Test feature columns do not match the model's training features."
        )

    print(f"Test feature shape: {X_test.shape}")
    print(f"Test readings: {len(X_test)}")
    print(f"Test shipments: {groups_test.nunique()}")

    return X_test, y_test, groups_test


def generate_predictions(model, X_test, threshold):
    print("\nGenerating predictions...")

    probabilities = model.predict_proba(X_test)[:, 1]
    predictions = (probabilities >= threshold).astype(int)

    return probabilities, predictions


def evaluate_predictions(y_test, probabilities, predictions):
    print("\nEvaluating test predictions...")

    metrics = {
        "accuracy": float(accuracy_score(y_test, predictions)),
        "precision": float(
            precision_score(y_test, predictions, zero_division=0)
        ),
        "recall": float(
            recall_score(y_test, predictions, zero_division=0)
        ),
        "f1_score": float(
            f1_score(y_test, predictions, zero_division=0)
        ),
        "pr_auc": float(
            average_precision_score(y_test, probabilities)
        ),
        "confusion_matrix": confusion_matrix(
            y_test, predictions
        ).tolist(),
        "test_readings": int(len(y_test)),
        "actual_breaches": int(y_test.sum()),
        "predicted_breaches": int(predictions.sum()),
    }

    print("\nTEST SET METRICS")
    print("=" * 50)

    for metric, value in metrics.items():
        print(f"{metric}: {value}")

    print("\nClassification report:")
    print(
        classification_report(
            y_test,
            predictions,
            target_names=["No future breach", "Future breach"],
            zero_division=0
        )
    )

    print("Confusion matrix:")
    print(confusion_matrix(y_test, predictions))

    return metrics


def save_predictions(
    X_test,
    y_test,
    groups_test,
    probabilities,
    predictions
):
    print("\nSaving individual predictions...")

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    results = pd.DataFrame({
        "shipment_code": groups_test,
        "actual_future_temperature_breach": y_test,
        "predicted_breach_probability": probabilities,
        "predicted_future_temperature_breach": predictions,
    })

    results.to_csv(PREDICTIONS_FILE, index=False)

    print(f"Predictions saved: {PREDICTIONS_FILE}")


def save_metrics(metrics, threshold):
    metrics["prediction_threshold"] = threshold
    metrics["prediction_horizon_minutes"] = 30
    metrics["evaluation_dataset"] = "Untouched shipment-grouped test set"
    metrics["data_source"] = "Synthetic shipment sensor data"
    metrics["production_ready"] = False

    with open(METRICS_FILE, "w", encoding="utf-8") as file:
        json.dump(metrics, file, indent=4)

    print(f"Test metrics saved: {METRICS_FILE}")


def main():
    model, metadata, threshold = load_model_and_metadata()

    X_test, y_test, groups_test = load_test_data(
        metadata["training_features"]
    )

    probabilities, predictions = generate_predictions(
        model,
        X_test,
        threshold
    )

    metrics = evaluate_predictions(
        y_test,
        probabilities,
        predictions
    )

    save_predictions(
        X_test,
        y_test,
        groups_test,
        probabilities,
        predictions
    )

    save_metrics(metrics, threshold)

    print("\nFuture breach prediction completed successfully.")


if __name__ == "__main__":
    main()
    