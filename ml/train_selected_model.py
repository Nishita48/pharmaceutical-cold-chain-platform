
import json
from pathlib import Path

import joblib
import pandas as pd

from sklearn.ensemble import RandomForestClassifier


PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = PROJECT_ROOT / "ml" / "datasets" / "prepared_future"
MODEL_DIR = PROJECT_ROOT / "ml" / "models"

MODEL_FILE = MODEL_DIR / "future_breach_random_forest.joblib"
METADATA_FILE = MODEL_DIR / "future_breach_random_forest_metadata.json"

PREDICTION_THRESHOLD = 0.43
RANDOM_STATE = 42


def load_training_data():
    print("Loading complete training dataset...")

    X_train = pd.read_csv(DATA_DIR / "X_train.csv")
    y_train = pd.read_csv(DATA_DIR / "y_train.csv").squeeze("columns")

    if len(X_train) != len(y_train):
        raise ValueError("Feature and target row counts do not match.")

    if X_train.isnull().any().any():
        raise ValueError("Training features contain missing values.")

    if y_train.nunique() != 2:
        raise ValueError("Training data must contain both target classes.")

    print(f"Training feature shape: {X_train.shape}")
    print(f"Training readings: {len(X_train)}")
    print("Target distribution:")
    print(y_train.value_counts().sort_index())

    return X_train, y_train


def build_model():
    return RandomForestClassifier(
        n_estimators=300,
        class_weight="balanced_subsample",
        random_state=RANDOM_STATE,
        n_jobs=-1
    )


def train_model(X_train, y_train):
    print("\nTraining selected Random Forest model...")

    model = build_model()
    model.fit(X_train, y_train)

    print("Model training completed.")

    return model


def save_model(model, X_train):
    print("\nSaving trained model...")

    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    joblib.dump(model, MODEL_FILE)

    metadata = {
        "model_name": "Random Forest",
        "prediction_target": "future_temperature_breach",
        "prediction_horizon_minutes": 30,
        "prediction_threshold": PREDICTION_THRESHOLD,
        "training_readings": int(len(X_train)),
        "training_features": list(X_train.columns),
        "n_estimators": 300,
        "class_weight": "balanced_subsample",
        "random_state": RANDOM_STATE,
        "validation_pr_auc": 0.912931,
        "validation_precision": 0.900000,
        "validation_recall": 0.935065,
        "validation_f1": 0.917197,
        "data_source": "Synthetic shipment sensor data",
        "production_ready": False
    }

    with open(METADATA_FILE, "w", encoding="utf-8") as file:
        json.dump(metadata, file, indent=4)

    print(f"Model saved: {MODEL_FILE}")
    print(f"Metadata saved: {METADATA_FILE}")


def main():
    X_train, y_train = load_training_data()

    model = train_model(X_train, y_train)

    save_model(model, X_train)

    print("\n" + "=" * 55)
    print("SELECTED MODEL TRAINING SUMMARY")
    print("=" * 55)
    print("Algorithm: Random Forest")
    print(f"Training readings: {len(X_train)}")
    print(f"Number of features: {X_train.shape[1]}")
    print(f"Number of trees: {model.n_estimators}")
    print(f"Prediction threshold: {PREDICTION_THRESHOLD}")
    print("Model training and saving completed successfully.")


if __name__ == "__main__":
    main()

