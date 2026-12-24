
import logging
from pathlib import Path

import pandas as pd

from utils.logging_config import configure_logging


logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATASET_FILE = PROJECT_ROOT / "ml" / "datasets" / "historical_sensor_data.csv"


def explore_dataset():
    """Explore the historical sensor dataset."""

    logger.info("Starting sensor dataset exploration")

    if not DATASET_FILE.exists():
        logger.error("Historical sensor dataset not found: %s", DATASET_FILE)
        raise FileNotFoundError(DATASET_FILE)

    dataframe = pd.read_csv(DATASET_FILE)

    # 1. Dataset dimensions
    print("\n1. DATASET DIMENSIONS")
    print("---------------------")
    print("Rows:", dataframe.shape[0])
    print("Columns:", dataframe.shape[1])

    # 2. Column names and data types
    print("\n2. COLUMN INFORMATION")
    print("---------------------")
    dataframe.info()

    # 3. Statistical summary
    print("\n3. STATISTICAL SUMMARY")
    print("----------------------")
    print(dataframe.describe())

    # 4. Missing values
    print("\n4. MISSING VALUES")
    print("-----------------")
    print(dataframe.isnull().sum())

    # 5. Unique values
    print("\n5. UNIQUE VALUES")
    print("----------------")
    print("Unique shipments:", dataframe["shipment_id"].nunique())
    print("Unique sensor IDs:", dataframe["sensor_id"].nunique())
    print("Available sensor IDs:")
    print(dataframe["sensor_id"].dropna().unique())

    # 6. Duplicate records
    print("\n6. DUPLICATE RECORDS")
    print("--------------------")
    print("Duplicate rows:", dataframe.duplicated().sum())

    # 7. Temperature statistics
    print("\n7. TEMPERATURE STATISTICS")
    print("-------------------------")
    print(dataframe["temperature_c"].describe())

    # 8. Humidity statistics
    print("\n8. HUMIDITY STATISTICS")
    print("---------------------")
    print(dataframe["humidity_percent"].describe())

    logger.info("Sensor dataset exploration completed successfully")


if __name__ == "__main__":
    configure_logging()
    explore_dataset()
