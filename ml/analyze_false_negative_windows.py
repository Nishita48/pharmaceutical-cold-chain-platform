
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = PROJECT_ROOT / "ml" / "datasets"
PREPARED_DIR = DATA_DIR / "prepared_future"
REPORT_DIR = PROJECT_ROOT / "ml" / "reports"

FALSE_NEGATIVES_FILE = REPORT_DIR / "false_negative_analysis.csv"
FEATURES_FILE = DATA_DIR / "future_breach_features.csv"
LABELS_FILE = DATA_DIR / "future_breach_labels.csv"
X_TEST_FILE = PREPARED_DIR / "X_test.csv"

OUTPUT_FILE = REPORT_DIR / "false_negative_future_windows.csv"

HORIZON_READINGS = 6


def load_data():
    print("Loading false negatives and source datasets...")

    false_negatives = pd.read_csv(FALSE_NEGATIVES_FILE)
    features = pd.read_csv(FEATURES_FILE)
    labels = pd.read_csv(LABELS_FILE)
    X_test = pd.read_csv(X_TEST_FILE)

    if len(features) != len(labels):
        raise ValueError("Feature and source dataset row counts do not match.")

    if len(false_negatives) == 0:
        raise ValueError("No false negatives were found.")

    print(f"False negatives: {len(false_negatives)}")
    print(f"Feature records: {len(features)}")
    print(f"Source sensor records: {len(labels)}")

    return false_negatives, features, labels, X_test


def map_false_negatives(false_negatives, features, X_test):
    print("\nMapping false negatives to their original sensor records...")

    feature_columns = list(X_test.columns)

    required_columns = ["shipment_code"] + feature_columns

    for column in required_columns:
        if column not in false_negatives.columns:
            raise ValueError(f"Missing column in false negatives: {column}")

        if column not in features.columns:
            raise ValueError(f"Missing column in feature dataset: {column}")

    source_features = features[required_columns].copy()
    source_features["feature_row"] = features.index

    mapped = false_negatives.merge(
        source_features,
        on=required_columns,
        how="left",
        validate="many_to_one"
    )

    if mapped["feature_row"].isnull().any():
        raise ValueError("Some false negatives could not be mapped.")

    mapped["feature_row"] = mapped["feature_row"].astype(int)

    print(f"Successfully mapped {len(mapped)} false negatives.")

    return mapped


def prepare_source_readings(features, labels):
    print("\nPreparing chronological shipment readings...")

    source_features = features.copy().reset_index(drop=True)
    source_labels = labels.copy().reset_index(drop=True)

    # The two datasets originate from the same generated readings.
    # Verify their original row alignment before sorting.
    if not source_features["shipment_code"].equals(
        source_labels["shipment_code"]
    ):
        raise ValueError("Shipment order differs between source datasets.")

    if not source_features["temperature_c"].equals(
        source_labels["temperature_c"]
    ):
        raise ValueError("Temperature readings differ between source datasets.")

    source_features["feature_row"] = source_features.index

    source_labels["recorded_at"] = pd.to_datetime(
        source_labels["recorded_at"],
        utc=True
    )

    source_labels["sequence"] = (
        source_labels.groupby("shipment_code").cumcount()
    )

    source_features["sequence"] = (
        source_features.groupby("shipment_code").cumcount()
    )

    return source_features, source_labels


def extract_future_windows(
    mapped_false_negatives,
    source_features,
    source_labels
):
    print("\nExtracting the next six readings for each false negative...")

    mapped = mapped_false_negatives.merge(
        source_features[
            ["feature_row", "shipment_code", "sequence"]
        ],
        on=["feature_row", "shipment_code"],
        how="left",
        validate="one_to_one"
    )

    if mapped["sequence"].isnull().any():
        raise ValueError("Could not locate false-negative sequence positions.")

    windows = []

    for _, missed in mapped.iterrows():
        shipment = missed["shipment_code"]
        current_sequence = int(missed["sequence"])

        shipment_readings = source_labels[
            source_labels["shipment_code"] == shipment
        ]

        future_readings = shipment_readings[
            (shipment_readings["sequence"] > current_sequence)
            & (
                shipment_readings["sequence"]
                <= current_sequence + HORIZON_READINGS
            )
        ]

        if len(future_readings) != HORIZON_READINGS:
            raise ValueError(
                f"Incomplete future window for {shipment}, "
                f"sequence {current_sequence}."
            )

        for _, reading in future_readings.iterrows():
            temperature = float(reading["temperature_c"])
            minimum = float(reading["min_temperature_c"])
            maximum = float(reading["max_temperature_c"])

            breach = int(
                temperature < minimum or temperature > maximum
            )

            windows.append({
                "shipment_code": shipment,
                "missed_reading_sequence": current_sequence,
                "missed_current_temperature_c": missed["temperature_c"],
                "missed_prediction_probability": (
                    missed["predicted_breach_probability"]
                ),
                "future_sequence": int(reading["sequence"]),
                "future_recorded_at": reading["recorded_at"],
                "future_temperature_c": temperature,
                "min_temperature_c": minimum,
                "max_temperature_c": maximum,
                "future_reading_breach": breach,
            })

    return pd.DataFrame(windows)


def display_summary(windows):
    print("\n" + "=" * 65)
    print("FALSE NEGATIVE FUTURE-WINDOW ANALYSIS")
    print("=" * 65)

    print(f"False-negative cases analysed: {windows['missed_reading_sequence'].nunique()}")
    print(f"Future readings examined: {len(windows)}")

    print("\nFuture readings by breach status:")
    print(
        windows["future_reading_breach"]
        .value_counts()
        .sort_index()
        .rename(index={0: "Within range", 1: "Outside range"})
    )

    print("\nFuture temperature readings:")
    print(
        windows[
            [
                "shipment_code",
                "missed_current_temperature_c",
                "future_sequence",
                "future_temperature_c",
                "future_reading_breach",
            ]
        ].to_string(index=False)
    )

    print("\nBreach counts by missed prediction:")
    print(
        windows.groupby(
            ["shipment_code", "missed_reading_sequence"]
        )["future_reading_breach"].sum().to_string()
    )


def main():
    false_negatives, features, labels, X_test = load_data()

    mapped = map_false_negatives(
        false_negatives,
        features,
        X_test
    )

    source_features, source_labels = prepare_source_readings(
        features,
        labels
    )

    windows = extract_future_windows(
        mapped,
        source_features,
        source_labels
    )

    display_summary(windows)

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    windows.to_csv(OUTPUT_FILE, index=False)

    print(f"\nDetailed future windows saved to: {OUTPUT_FILE}")
    print("\nFuture-window analysis completed successfully.")


if __name__ == "__main__":
    main()
