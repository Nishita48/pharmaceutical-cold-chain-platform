
import logging
from pathlib import Path

import pandas as pd

from utils.logging_config import configure_logging


logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = PROJECT_ROOT / "ml" / "datasets" / "labelled_sensor_data.csv"
OUTPUT_FILE = PROJECT_ROOT / "ml" / "datasets" / "cleaned_sensor_data.csv"


def handle_missing_values():
    """Handle missing values in the labelled sensor dataset."""

    logger.info("Starting missing-value handling")

    if not INPUT_FILE.exists():
        logger.error("Labelled dataset not found: %s", INPUT_FILE)
        raise FileNotFoundError(INPUT_FILE)

    # Step 1: Load the labelled dataset
    dataframe = pd.read_csv(INPUT_FILE)

    print("\nMISSING VALUES BEFORE HANDLING")
    print("------------------------------")
    print(dataframe.isnull().sum())

    # Step 2: Remove sensor_id
    # It is an identifier with 50 missing values out of 52 records.
    dataframe = dataframe.drop(columns=["sensor_id"])

    logger.info("Removed sensor_id due to excessive missing values")

    # Step 3: Verify missing values after handling
    print("\nMISSING VALUES AFTER HANDLING")
    print("-----------------------------")
    print(dataframe.isnull().sum())

    total_missing = dataframe.isnull().sum().sum()

    if total_missing > 0:
        raise ValueError(
            f"Dataset still contains {total_missing} missing values"
        )

    # Step 4: Save the cleaned dataset
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    dataframe.to_csv(OUTPUT_FILE, index=False)

    print("\nMISSING VALUE HANDLING SUMMARY")
    print("------------------------------")
    print("Total records:", len(dataframe))
    print("Total columns:", len(dataframe.columns))
    print("Remaining missing values:", total_missing)
    print("Saved file:", OUTPUT_FILE)

    logger.info("Missing-value handling completed successfully")

    return dataframe


if __name__ == "__main__":
    configure_logging()
    handle_missing_values()
