
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = PROJECT_ROOT / "ml" / "datasets" / "prepared_future"
REPORT_DIR = PROJECT_ROOT / "ml" / "reports"

PREDICTIONS_FILE = REPORT_DIR / "future_breach_predictions.csv"
X_TEST_FILE = DATA_DIR / "X_test.csv"

OUTPUT_FILE = REPORT_DIR / "false_negative_analysis.csv"


def load_data():
    print("Loading prediction results and test features...")

    predictions = pd.read_csv(PREDICTIONS_FILE)
    X_test = pd.read_csv(X_TEST_FILE)

    if len(predictions) != len(X_test):
        raise ValueError(
            "Prediction and test feature row counts do not match."
        )

    # Both files retain the original test dataset row order.
    combined = pd.concat(
        [predictions.reset_index(drop=True),
         X_test.reset_index(drop=True)],
        axis=1
    )

    print(f"Total test readings: {len(combined)}")

    return combined


def identify_false_negatives(df):
    print("\nIdentifying false negatives...")

    false_negatives = df[
        (df["actual_future_temperature_breach"] == 1)
        & (df["predicted_future_temperature_breach"] == 0)
    ].copy()

    false_negatives = false_negatives.sort_values(
        by="predicted_breach_probability"
    )

    print(f"False negatives identified: {len(false_negatives)}")

    return false_negatives


def display_analysis(false_negatives):
    print("\n" + "=" * 65)
    print("FALSE NEGATIVE ANALYSIS")
    print("=" * 65)

    if false_negatives.empty:
        print("No false negatives found.")
        return

    useful_columns = [
        "shipment_code",
        "predicted_breach_probability",
        "temperature_c",
        "min_temperature_c",
        "max_temperature_c",
        "temperature_deviation",
        "distance_from_upper_limit",
        "distance_from_lower_limit",
        "temperature_change_5min",
        "temperature_change_15min",
        "temperature_change_30min",
    ]

    available_columns = [
        column for column in useful_columns
        if column in false_negatives.columns
    ]

    print("\nMissed breach details:")
    print(
        false_negatives[available_columns].to_string(index=False)
    )

    print("\nProbability summary:")
    print(
        false_negatives["predicted_breach_probability"].describe()
    )

    print("\nFalse negatives by shipment:")
    print(
        false_negatives["shipment_code"]
        .value_counts()
        .to_string()
    )

    print("\nTemperature summary:")
    print(
        false_negatives[
            [
                "temperature_c",
                "min_temperature_c",
                "max_temperature_c"
            ]
        ].describe().round(3)
    )


def save_analysis(false_negatives):
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    false_negatives.to_csv(OUTPUT_FILE, index=False)

    print(f"\nFalse negative analysis saved to: {OUTPUT_FILE}")


def main():
    df = load_data()

    false_negatives = identify_false_negatives(df)

    display_analysis(false_negatives)

    save_analysis(false_negatives)

    print("\nFalse negative analysis completed.")


if __name__ == "__main__":
    main()
