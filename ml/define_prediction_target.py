
import logging
from pathlib import Path

import pandas as pd

from database.connection import get_connection
from utils.logging_config import configure_logging


logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = PROJECT_ROOT / "ml" / "datasets" / "historical_sensor_data.csv"
OUTPUT_FILE = PROJECT_ROOT / "ml" / "datasets" / "labelled_sensor_data.csv"


def define_prediction_target():
    """Create temperature excursion labels for historical sensor readings."""

    logger.info("Starting prediction target generation")

    if not INPUT_FILE.exists():
        logger.error("Historical dataset not found: %s", INPUT_FILE)
        raise FileNotFoundError(INPUT_FILE)

    # Step 1: Load historical sensor readings
    dataframe = pd.read_csv(INPUT_FILE)

    logger.info("Loaded %d historical sensor readings", len(dataframe))

    # Step 2: Retrieve medicine temperature limits
    query = """
        SELECT
            sr.reading_id,
            m.medicine_name,
            m.min_temperature_c,
            m.max_temperature_c
        FROM sensor_readings_cleaned sr
        JOIN shipments s
            ON sr.shipment_id = s.shipment_id
        JOIN medicines m
            ON s.medicine_id = m.medicine_id;
    """

    connection = None

    try:
        connection = get_connection()

        with connection.cursor() as cursor:
            cursor.execute(query)
            records = cursor.fetchall()
            columns = [
                description.name
                for description in cursor.description
            ]

        medicine_limits = pd.DataFrame(records, columns=columns)

        logger.info(
            "Retrieved temperature limits for %d readings",
            len(medicine_limits)
        )

    except Exception:
        logger.exception("Failed to retrieve medicine temperature limits")
        raise

    finally:
        if connection is not None:
            connection.close()
            logger.info("Database connection closed")

    # Step 3: Match readings with medicine temperature limits
    dataframe = dataframe.merge(
        medicine_limits,
        on="reading_id",
        how="left",
        validate="one_to_one"
    )

    if dataframe[
        ["min_temperature_c", "max_temperature_c"]
    ].isnull().any().any():
        raise ValueError(
            "Some sensor readings do not have matching medicine limits"
        )

    # Step 4: Create the prediction target
    dataframe["temperature_excursion"] = (
        (dataframe["temperature_c"] < dataframe["min_temperature_c"])
        |
        (dataframe["temperature_c"] > dataframe["max_temperature_c"])
    ).astype(int)

    # Step 5: Save the labelled dataset
    dataframe.to_csv(OUTPUT_FILE, index=False)

    logger.info("Labelled dataset saved to %s", OUTPUT_FILE)

    print("\nPREDICTION TARGET GENERATION")
    print("----------------------------")
    print("Total readings:", len(dataframe))
    print("Temperature excursions:", dataframe["temperature_excursion"].sum())
    print(
        "Normal readings:",
        (dataframe["temperature_excursion"] == 0).sum()
    )
    print("Saved file:", OUTPUT_FILE)

    print("\nSample labelled records:")
    print(
        dataframe[
            [
                "reading_id",
                "medicine_name",
                "temperature_c",
                "min_temperature_c",
                "max_temperature_c",
                "temperature_excursion"
            ]
        ].head(10)
    )

    logger.info("Prediction target generation completed successfully")

    return dataframe


if __name__ == "__main__":
    configure_logging()
    define_prediction_target()
