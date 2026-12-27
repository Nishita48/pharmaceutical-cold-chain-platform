
import logging
from pathlib import Path

import pandas as pd

from utils.logging_config import configure_logging


logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = PROJECT_ROOT / "ml" / "datasets" / "cleaned_sensor_data.csv"
OUTPUT_FILE = PROJECT_ROOT / "ml" / "datasets" / "selected_features.csv"


def identify_features():
    """Select relevant features for temperature excursion detection."""

    logger.info("Starting ML feature selection")

    if not INPUT_FILE.exists():
        raise FileNotFoundError(INPUT_FILE)

    dataframe = pd.read_csv(INPUT_FILE)

    feature_columns = [
        "temperature_c",
        "humidity_percent",
        "latitude",
        "longitude",
        "medicine_name",
        "recorded_at",
        "min_temperature_c",
        "max_temperature_c",
    ]

    target_column = "temperature_excursion"

    required_columns = feature_columns + [target_column]

    missing_columns = [
        column
        for column in required_columns
        if column not in dataframe.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Required columns are missing: {missing_columns}"
        )

    selected_dataframe = dataframe[required_columns].copy()

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    selected_dataframe.to_csv(OUTPUT_FILE, index=False)

    print("\nFEATURE SELECTION SUMMARY")
    print("-------------------------")
    print("Original dataset shape:", dataframe.shape)
    print("Selected dataset shape:", selected_dataframe.shape)

    print("\nSelected features:")
    for column in feature_columns:
        print("-", column)

    print("\nTarget column:", target_column)
    print("\nSaved file:", OUTPUT_FILE)

    logger.info("ML feature selection completed successfully")

    return selected_dataframe


if __name__ == "__main__":
    configure_logging()
    identify_features()
