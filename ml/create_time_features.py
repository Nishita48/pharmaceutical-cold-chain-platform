
import logging
from pathlib import Path

import pandas as pd

from utils.logging_config import configure_logging


logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = PROJECT_ROOT / "ml" / "datasets" / "temperature_features.csv"
OUTPUT_FILE = PROJECT_ROOT / "ml" / "datasets" / "time_features.csv"


def create_time_features():
    """Extract time-based features from sensor reading timestamps."""

    logger.info("Starting time-based feature creation")

    if not INPUT_FILE.exists():
        raise FileNotFoundError(INPUT_FILE)

    dataframe = pd.read_csv(INPUT_FILE)

    # Convert recorded_at from string to datetime
    dataframe["recorded_at"] = pd.to_datetime(
        dataframe["recorded_at"],
        errors="raise"
    )

    # Extract time-based features
    dataframe["reading_hour"] = dataframe["recorded_at"].dt.hour
    dataframe["reading_day"] = dataframe["recorded_at"].dt.day
    dataframe["reading_day_of_week"] = dataframe["recorded_at"].dt.day_of_week
    dataframe["reading_month"] = dataframe["recorded_at"].dt.month

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    dataframe.to_csv(OUTPUT_FILE, index=False)

    print("\nTIME-BASED FEATURE SUMMARY")
    print("-------------------------")
    print("Total records:", len(dataframe))

    print("\nGenerated time-based features:")
    print(
        dataframe[
            [
                "recorded_at",
                "reading_hour",
                "reading_day",
                "reading_day_of_week",
                "reading_month"
            ]
        ].head(10).to_string(index=False)
    )

    print("\nSaved file:", OUTPUT_FILE)

    logger.info("Time-based feature creation completed successfully")

    return dataframe


if __name__ == "__main__":
    configure_logging()
    create_time_features()
