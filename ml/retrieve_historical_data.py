
import logging
from pathlib import Path

import pandas as pd

from database.connection import get_connection
from utils.logging_config import configure_logging


logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = PROJECT_ROOT / "ml" / "datasets"
OUTPUT_FILE = OUTPUT_DIR / "historical_sensor_data.csv"


def retrieve_historical_data():
    """Retrieve cleaned historical sensor readings from PostgreSQL."""

    logger.info("Starting historical sensor data retrieval")

    query = """
        SELECT
            reading_id,
            raw_reading_id,
            shipment_id,
            sensor_id,
            temperature_c,
            humidity_percent,
            latitude,
            longitude,
            recorded_at,
            processed_at
        FROM sensor_readings_cleaned
        ORDER BY recorded_at;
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

        dataframe = pd.DataFrame(records, columns=columns)

        logger.info(
            "Retrieved %d historical sensor readings",
            len(dataframe)
        )

        if dataframe.empty:
            logger.warning("No historical sensor readings found")
            return dataframe

        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        dataframe.to_csv(OUTPUT_FILE, index=False)

        logger.info("Historical dataset saved to %s", OUTPUT_FILE)

        print("\nHistorical Sensor Dataset")
        print("-------------------------")
        print("Total records:", len(dataframe))
        print("Total columns:", len(dataframe.columns))
        print("Saved file:", OUTPUT_FILE)

        print("\nFirst 5 records:")
        print(dataframe.head())

        return dataframe

    except Exception:
        logger.exception("Historical sensor data retrieval failed")
        raise

    finally:
        if connection is not None:
            connection.close()
            logger.info("Database connection closed")


if __name__ == "__main__":
    configure_logging()
    retrieve_historical_data()
