
import numpy as np
import pandas as pd


MODEL_FEATURES = [
    "temperature_c",
    "humidity_percent",
    "latitude",
    "longitude",
    "min_temperature_c",
    "max_temperature_c",
    "temperature_range",
    "temperature_midpoint",
    "temperature_deviation",
    "distance_from_upper_limit",
    "distance_from_lower_limit",
    "temperature_lag_1",
    "has_history_1",
    "temperature_lag_3",
    "has_history_3",
    "temperature_lag_6",
    "has_history_6",
    "temperature_change_5min",
    "temperature_change_15min",
    "temperature_change_30min",
    "temperature_rolling_mean_3",
    "temperature_rolling_min_3",
    "temperature_rolling_max_3",
    "temperature_rolling_std_3",
    "temperature_rolling_mean_6",
    "temperature_rolling_min_6",
    "temperature_rolling_max_6",
    "temperature_rolling_std_6",
    "temperature_rolling_mean_12",
    "temperature_rolling_min_12",
    "temperature_rolling_max_12",
    "temperature_rolling_std_12",
    "hour_sin",
    "hour_cos",
    "day_of_week_sin",
    "day_of_week_cos",
]


def create_live_features(readings):
    """
    Generate the 36 model features for one shipment.

    Readings must be supplied in chronological order or contain
    a recorded_at field that can be used for sorting.

    Returns the feature vector for the latest reading.
    """

    if not readings:
        raise ValueError("No historical readings supplied.")

    df = pd.DataFrame(readings).copy()

    required_columns = [
        "temperature_c",
        "humidity_percent",
        "latitude",
        "longitude",
        "min_temperature_c",
        "max_temperature_c",
        "recorded_at",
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
            "Historical readings contain missing required values."
        )

    df["recorded_at"] = pd.to_datetime(
        df["recorded_at"],
        utc=True
    )

    df = df.sort_values(
        "recorded_at"
    ).reset_index(drop=True)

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

        df[lag_column] = df[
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

        rolling = df["temperature_c"].rolling(
            window=window,
            min_periods=1
        )

        df[f"temperature_rolling_mean_{window}"] = (
            rolling.mean()
        )

        df[f"temperature_rolling_min_{window}"] = (
            rolling.min()
        )

        df[f"temperature_rolling_max_{window}"] = (
            rolling.max()
        )

        df[f"temperature_rolling_std_{window}"] = (
            df["temperature_c"].rolling(
                window=window,
                min_periods=2
            ).std().fillna(0)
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

    # --------------------------------------------------
    # 6. Extract latest reading in exact model order
    # --------------------------------------------------

    latest_features = df.iloc[-1][MODEL_FEATURES]

    feature_vector = latest_features.to_frame().T

    if feature_vector.isnull().any().any():
        raise ValueError(
            "Generated live features contain missing values."
        )

    if not np.isfinite(
        feature_vector.to_numpy(dtype=float)
    ).all():
        raise ValueError(
            "Generated live features contain infinite values."
        )

    return feature_vector
