
from pathlib import Path

import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = (
    PROJECT_ROOT
    / "ml"
    / "datasets"
    / "future_breach_labels.csv"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "ml"
    / "datasets"
    / "future_breach_features.csv"
)

TARGET_COLUMN = "future_temperature_breach"

EXCLUDED_COLUMNS = [
    "medicine_code",
    "medicine_name",
    "recorded_at",
    "current_temperature_breach",
    "temperature_scenario",
]


def load_dataset():
    """Load and validate the future breach labelled dataset."""

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input dataset not found: {INPUT_FILE}"
        )

    df = pd.read_csv(INPUT_FILE)

    required_columns = [
        "shipment_code",
        "temperature_c",
        "humidity_percent",
        "latitude",
        "longitude",
        "recorded_at",
        "min_temperature_c",
        "max_temperature_c",
        TARGET_COLUMN,
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    if df[required_columns].isnull().any().any():
        raise ValueError(
            "Input dataset contains missing required values."
        )

    return df


def create_features(df):
    """Create features using current and historical readings only."""

    df = df.copy()

    df["recorded_at"] = pd.to_datetime(
        df["recorded_at"],
        utc=True
    )

    df = df.sort_values(
        ["shipment_code", "recorded_at"]
    ).reset_index(drop=True)

    grouped = df.groupby(
        "shipment_code",
        sort=False
    )

    # --------------------------------------------------
    # 1. Temperature range features
    # --------------------------------------------------

    df["temperature_range"] = (
        df["max_temperature_c"]
        - df["min_temperature_c"]
    )

    df["temperature_midpoint"] = (
        df["max_temperature_c"]
        + df["min_temperature_c"]
    ) / 2

    df["temperature_deviation"] = (
        df["temperature_c"]
        - df["temperature_midpoint"]
    )

    df["distance_from_upper_limit"] = (
        df["max_temperature_c"]
        - df["temperature_c"]
    )

    df["distance_from_lower_limit"] = (
        df["temperature_c"]
        - df["min_temperature_c"]
    )

    # --------------------------------------------------
    # 2. Historical temperature readings
    # --------------------------------------------------

    for lag in [1, 3, 6]:

        lag_column = f"temperature_lag_{lag}"

        df[lag_column] = grouped[
            "temperature_c"
        ].shift(lag)

        df[f"has_history_{lag}"] = (
            df[lag_column].notna().astype(int)
        )

        df[lag_column] = df[lag_column].fillna(
            df["temperature_c"]
        )

    # --------------------------------------------------
    # 3. Temperature changes
    # --------------------------------------------------

    df["temperature_change_5min"] = (
        df["temperature_c"]
        - df["temperature_lag_1"]
    )

    df["temperature_change_15min"] = (
        df["temperature_c"]
        - df["temperature_lag_3"]
    )

    df["temperature_change_30min"] = (
        df["temperature_c"]
        - df["temperature_lag_6"]
    )

    # --------------------------------------------------
    # 4. Rolling temperature statistics
    # --------------------------------------------------

    for window in [3, 6, 12]:

        rolling_group = grouped["temperature_c"]

        df[f"temperature_rolling_mean_{window}"] = (
            rolling_group.transform(
                lambda series: series.rolling(
                    window=window,
                    min_periods=1
                ).mean()
            )
        )

        df[f"temperature_rolling_min_{window}"] = (
            rolling_group.transform(
                lambda series: series.rolling(
                    window=window,
                    min_periods=1
                ).min()
            )
        )

        df[f"temperature_rolling_max_{window}"] = (
            rolling_group.transform(
                lambda series: series.rolling(
                    window=window,
                    min_periods=1
                ).max()
            )
        )

        df[f"temperature_rolling_std_{window}"] = (
            rolling_group.transform(
                lambda series: series.rolling(
                    window=window,
                    min_periods=2
                ).std()
            ).fillna(0)
        )

    # --------------------------------------------------
    # 5. Time-based features
    # --------------------------------------------------

    hour = df["recorded_at"].dt.hour
    day_of_week = df["recorded_at"].dt.day_of_week

    df["hour_sin"] = np.sin(
        2 * np.pi * hour / 24
    )

    df["hour_cos"] = np.cos(
        2 * np.pi * hour / 24
    )

    df["day_of_week_sin"] = np.sin(
        2 * np.pi * day_of_week / 7
    )

    df["day_of_week_cos"] = np.cos(
        2 * np.pi * day_of_week / 7
    )

    return df


def main():
    """Execute the future breach feature engineering pipeline."""

    print("=" * 60)
    print("FUTURE TEMPERATURE-BREACH FEATURE ENGINEERING")
    print("=" * 60)

    df = load_dataset()

    print("\nInput dataset shape:", df.shape)

    df = create_features(df)

    # Remove unwanted metadata but preserve shipment_code.
    df = df.drop(
        columns=EXCLUDED_COLUMNS,
        errors="ignore"
    )

    # Separate target from model features.
    target = df.pop(TARGET_COLUMN)

    # Append target as the final column.
    df[TARGET_COLUMN] = target

    # --------------------------------------------------
    # 6. Validate generated dataset
    # --------------------------------------------------

    if df.isnull().any().any():
        raise ValueError(
            "Feature dataset contains missing values."
        )

    if df.select_dtypes(include="number").isin(
        [np.inf, -np.inf]
    ).any().any():
        raise ValueError(
            "Feature dataset contains infinite values."
        )

    if "temperature_scenario" in df.columns:
        raise ValueError(
            "Simulation metadata leaked into dataset."
        )

    if "shipment_code" not in df.columns:
        raise ValueError(
            "Shipment grouping identifier is missing."
        )

    if TARGET_COLUMN not in df.columns:
        raise ValueError(
            "Prediction target is missing."
        )

    # Determine actual model input columns.
    model_features = [
        column
        for column in df.columns
        if column not in [
            "shipment_code",
            TARGET_COLUMN
        ]
    ]

    # --------------------------------------------------
    # 7. Save generated dataset
    # --------------------------------------------------

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    df.to_csv(
        OUTPUT_FILE,
        index=False
    )

    print("\nFEATURE ENGINEERING COMPLETED")
    print("-" * 60)

    print("Output shape:", df.shape)

    print(
        "Number of model features:",
        len(model_features)
    )

    print("Grouping column: shipment_code")
    print("Target column:", TARGET_COLUMN)

    print(
        "Missing values:",
        df.isnull().sum().sum()
    )

    print(
        "Infinite values:",
        df.select_dtypes(include="number")
        .isin([np.inf, -np.inf]).sum().sum()
    )

    print(
        "\nUnique shipments:",
        df["shipment_code"].nunique()
    )

    print(
        "\nTarget distribution:\n",
        df[TARGET_COLUMN].value_counts().sort_index()
    )

    print("\nGenerated model features:")

    for column in model_features:
        print("-", column)

    print("\nOutput saved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
