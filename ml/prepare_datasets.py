
import logging
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

from utils.logging_config import configure_logging


logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = PROJECT_ROOT / "ml" / "datasets" / "cleaned_sensor_data.csv"
OUTPUT_DIR = PROJECT_ROOT / "ml" / "datasets" / "prepared"


def prepare_datasets():
    """Split the cleaned dataset into training and testing datasets."""

    logger.info("Starting training and testing dataset preparation")

    if not INPUT_FILE.exists():
        raise FileNotFoundError(INPUT_FILE)

    dataframe = pd.read_csv(INPUT_FILE)

    # Select features
    feature_columns = [
        "temperature_c",
        "humidity_percent",
        "latitude",
        "longitude",
        "min_temperature_c",
        "max_temperature_c",
    ]

    X = dataframe[feature_columns]

    # Select prediction target
    y = dataframe["temperature_excursion"]

    # Split dataset into training and testing sets
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42,
        stratify=y
    )

    # Create output directory
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Save datasets
    X_train.to_csv(OUTPUT_DIR / "X_train.csv", index=False)
    X_test.to_csv(OUTPUT_DIR / "X_test.csv", index=False)
    y_train.to_csv(OUTPUT_DIR / "y_train.csv", index=False)
    y_test.to_csv(OUTPUT_DIR / "y_test.csv", index=False)

    print("\nTRAINING AND TESTING DATASET SUMMARY")
    print("------------------------------------")
    print("Original records:", len(dataframe))
    print("Training records:", len(X_train))
    print("Testing records:", len(X_test))

    print("\nTraining target distribution:")
    print(y_train.value_counts())

    print("\nTesting target distribution:")
    print(y_test.value_counts())

    print("\nSaved datasets to:", OUTPUT_DIR)

    logger.info("Training and testing datasets prepared successfully")


if __name__ == "__main__":
    configure_logging()
    prepare_datasets()
