
from pathlib import Path

import pandas as pd

from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    precision_recall_curve,
)
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.utils.class_weight import compute_sample_weight


PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = PROJECT_ROOT / "ml" / "datasets" / "prepared_future"
REPORT_DIR = PROJECT_ROOT / "ml" / "reports"

VALIDATION_SIZE = 0.20
RANDOM_STATE = 42


def load_datasets():
    print("Loading prepared future breach datasets...")

    X_train = pd.read_csv(DATA_DIR / "X_train.csv")
    y_train = pd.read_csv(DATA_DIR / "y_train.csv").squeeze("columns")
    groups_train = pd.read_csv(DATA_DIR / "groups_train.csv").squeeze("columns")

    if not (len(X_train) == len(y_train) == len(groups_train)):
        raise ValueError("Training features, targets and groups have different lengths.")

    if y_train.nunique() < 2:
        raise ValueError("Training data must contain both target classes.")

    if X_train.isnull().any().any():
        raise ValueError("Training features contain missing values.")

    print(f"Training feature shape: {X_train.shape}")
    print(f"Training readings: {len(X_train)}")
    print(f"Unique training shipments: {groups_train.nunique()}")
    print("Target distribution:")
    print(y_train.value_counts().sort_index())

    return X_train, y_train, groups_train


def split_training_validation(X, y, groups):
    print("\nCreating shipment-grouped training and validation sets...")

    splitter = GroupShuffleSplit(
        n_splits=1,
        test_size=VALIDATION_SIZE,
        random_state=RANDOM_STATE
    )

    train_indices, validation_indices = next(
        splitter.split(X, y, groups=groups)
    )

    X_internal_train = X.iloc[train_indices]
    X_validation = X.iloc[validation_indices]

    y_internal_train = y.iloc[train_indices]
    y_validation = y.iloc[validation_indices]

    train_groups = set(groups.iloc[train_indices])
    validation_groups = set(groups.iloc[validation_indices])

    if train_groups.intersection(validation_groups):
        raise ValueError("Shipment leakage detected in validation split.")

    if y_internal_train.nunique() < 2 or y_validation.nunique() < 2:
        raise ValueError("Both internal training and validation sets need both classes.")

    print(f"Internal training shipments: {len(train_groups)}")
    print(f"Internal training readings: {len(X_internal_train)}")
    print(f"Validation shipments: {len(validation_groups)}")
    print(f"Validation readings: {len(X_validation)}")
    print("No shipment overlap detected.")

    return (
        X_internal_train,
        X_validation,
        y_internal_train,
        y_validation,
    )


def build_models():
    return {
        "Logistic Regression": Pipeline([
            ("scaler", StandardScaler()),
            ("model", LogisticRegression(
                class_weight="balanced",
                max_iter=2000,
                random_state=RANDOM_STATE
            ))
        ]),

        "Random Forest": RandomForestClassifier(
            n_estimators=300,
            class_weight="balanced_subsample",
            random_state=RANDOM_STATE,
            n_jobs=-1
        ),

        "Gradient Boosting": GradientBoostingClassifier(
            n_estimators=150,
            learning_rate=0.05,
            max_depth=3,
            random_state=RANDOM_STATE
        )
    }


def find_best_f1_threshold(y_true, probabilities):
    precision, recall, thresholds = precision_recall_curve(
        y_true,
        probabilities
    )

    if len(thresholds) == 0:
        return 0.5

    f1_values = (
        2 * precision[:-1] * recall[:-1]
        / (precision[:-1] + recall[:-1] + 1e-10)
    )

    best_index = f1_values.argmax()

    return float(thresholds[best_index])


def evaluate_model(name, model, X_validation, y_validation):
    probabilities = model.predict_proba(X_validation)[:, 1]

    # Standard threshold for an initial comparison.
    default_predictions = (probabilities >= 0.5).astype(int)

    # Select a threshold using validation data only.
    best_threshold = find_best_f1_threshold(
        y_validation,
        probabilities
    )

    tuned_predictions = (probabilities >= best_threshold).astype(int)

    results = {
        "model": name,
        "validation_pr_auc": average_precision_score(
            y_validation, probabilities
        ),
        "default_precision": precision_score(
            y_validation, default_predictions, zero_division=0
        ),
        "default_recall": recall_score(
            y_validation, default_predictions, zero_division=0
        ),
        "default_f1": f1_score(
            y_validation, default_predictions, zero_division=0
        ),
        "best_f1_threshold": best_threshold,
        "tuned_precision": precision_score(
            y_validation, tuned_predictions, zero_division=0
        ),
        "tuned_recall": recall_score(
            y_validation, tuned_predictions, zero_division=0
        ),
        "tuned_f1": f1_score(
            y_validation, tuned_predictions, zero_division=0
        ),
    }

    print(f"\n{'=' * 55}")
    print(name)
    print("=" * 55)

    for key, value in results.items():
        if key != "model":
            print(f"{key}: {value:.4f}")

    print("\nConfusion matrix at tuned threshold:")
    print(confusion_matrix(y_validation, tuned_predictions))

    return results


def train_and_compare(
    X_train,
    y_train,
    X_validation,
    y_validation
):
    models = build_models()
    results = []

    for name, model in models.items():
        print(f"\nTraining {name}...")

        if name == "Gradient Boosting":
            sample_weights = compute_sample_weight(
                class_weight="balanced",
                y=y_train
            )
            model.fit(
                X_train,
                y_train,
                model__sample_weight=sample_weights
                if isinstance(model, Pipeline)
                else None
            ) if isinstance(model, Pipeline) else model.fit(
                X_train,
                y_train,
                sample_weight=sample_weights
            )
        else:
            model.fit(X_train, y_train)

        results.append(
            evaluate_model(
                name,
                model,
                X_validation,
                y_validation
            )
        )

    return results


def save_results(results):
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    results_df = pd.DataFrame(results)
    results_df = results_df.sort_values(
        by="validation_pr_auc",
        ascending=False
    )

    output_file = REPORT_DIR / "future_model_comparison.csv"
    results_df.to_csv(output_file, index=False)

    print("\nMODEL COMPARISON")
    print("=" * 70)
    print(results_df.to_string(index=False))
    print(f"\nResults saved to: {output_file}")


def main():
    X, y, groups = load_datasets()

    (
        X_internal_train,
        X_validation,
        y_internal_train,
        y_validation,
    ) = split_training_validation(X, y, groups)

    results = train_and_compare(
        X_internal_train,
        y_internal_train,
        X_validation,
        y_validation
    )

    save_results(results)

    print("\nModel training and validation comparison completed.")


if __name__ == "__main__":
    main()
