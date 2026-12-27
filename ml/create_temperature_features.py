
import logging
from pathlib import Path

import pandas as pd

from utils.logging_config import configure_logging


logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = PROJECT_ROOT / "ml" / "datasets" / "selected_features.csv"
OUTPUT_FILE = PROJECT_ROOT / "ml" / "datasets" / "temperature_features.csv"


def create_temperature_features():
    """Create additional features from temperature readings."""

    logger.info("Starting temperature feature creation")

    if not INPUT_FILE.exists():
        raise FileNotFoundError(INPUT_FILE)

    dataframe = pd.read_csv(INPUT_FILE)

    # Calculate difference from permitted temperature limits
    dataframe["temperature_deviation_from_min"] = (
        dataframe["temperature_c"] - dataframe["min_temperature_c"]
    )

    dataframe["temperature_deviation_from_max"] = (
        dataframe["max_temperature_c"] - dataframe["temperature_c"]
    )

    # Identify the temperature range status
    dataframe["temperature_range_status"] = "within_range"

    dataframe.loc[
        dataframe["temperature_c"] < dataframe["min_temperature_c"],
        "temperature_range_status"
    ] = "below_range"

    dataframe.loc[
        dataframe["temperature_c"] > dataframe["max_temperature_c"],
        "temperature_range_status"
    ] = "above_range"

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    dataframe.to_csv(OUTPUT_FILE, index=False)

    print("\nTEMPERATURE FEATURE SUMMARY")
    print("---------------------------")
    print("Total records:", len(dataframe))

    print("\nTemperature range status:")
    print(dataframe["temperature_range_status"].value_counts())

    print("\nSample temperature features:")
    print(
        dataframe[
            [
                "temperature_c",
                "min_temperature_c",
                "max_temperature_c",
                "temperature_deviation_from_min",
                "temperature_deviation_from_max",
                "temperature_range_status"
            ]
        ].head(10).to_string(index=False)
    )

    print("\nSaved file:", OUTPUT_FILE)

    logger.info("Temperature feature creation completed successfully")

    return dataframe


if __name__ == "__main__":
    configure_logging()
    create_temperature_features()
