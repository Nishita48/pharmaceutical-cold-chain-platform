
import json
import sys
import logging
import psycopg

from pathlib import Path
from datetime import datetime

from ingestion.clean_readings import clean_readings

# Allow importing connection.py from this folder
sys.path.insert(0, str(Path(__file__).resolve().parent))

from connection import get_connection
from utils.logging_config import configure_logging

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_FILE = (
    PROJECT_ROOT
    / "data-generator"
    / "generated_shipments.json"
)


def load_generated_shipments():
    """Load shipment data from the generated JSON file."""

    logger.info("Loading generated shipment data")

    if not DATA_FILE.exists():
        logger.error("Generated shipment data file not found")
        raise FileNotFoundError(
            "Generated shipment data not found. "
            "Run the data generator first."
        )

    with open(DATA_FILE, "r", encoding="utf-8") as file:
        shipments = json.load(file)

    logger.info(
        "Generated shipment data loaded successfully. Total shipments: %d",
        len(shipments)
    )

    return shipments


def parse_timestamp(value):
    """Convert ISO timestamp strings into Python datetime objects."""

    if not value:
        return None

    return datetime.fromisoformat(
        value.replace("Z", "+00:00")
    ).replace(tzinfo=None)


def insert_shipments(shipments):
    """Insert shipment records and return their database IDs."""

    logger.info(
        "Starting shipment insertion. Total shipments received: %d",
        len(shipments)
    )

    inserted_count = 0
    skipped_count = 0
    shipment_ids = {}

    try:
        with get_connection() as connection:
            with connection.cursor() as cursor:

                for shipment in shipments:

                    cursor.execute(
                        """
                        SELECT shipment_id
                        FROM shipments
                        WHERE shipment_code = %s;
                        """,
                        (shipment["shipment_code"],)
                    )

                    existing = cursor.fetchone()

                    if existing:
                        shipment_ids[shipment["shipment_code"]] = existing[0]
                        skipped_count += 1

                        logger.debug(
                            "Duplicate shipment skipped: %s",
                            shipment["shipment_code"]
                        )
                        continue

                    cursor.execute(
                        """
                        SELECT medicine_id
                        FROM medicines
                        WHERE medicine_code = %s;
                        """,
                        (shipment["medicine_code"],)
                    )

                    medicine = cursor.fetchone()

                    if not medicine:
                        raise ValueError(
                            f"Medicine not found: {shipment['medicine_code']}"
                        )

                    cursor.execute(
                        """
                        SELECT vehicle_id
                        FROM vehicles
                        WHERE vehicle_code = %s;
                        """,
                        (shipment["vehicle_code"],)
                    )

                    vehicle = cursor.fetchone()

                    if not vehicle:
                        raise ValueError(
                            f"Vehicle not found: {shipment['vehicle_code']}"
                        )

                    cursor.execute(
                        """
                        INSERT INTO shipments (
                            shipment_code,
                            medicine_id,
                            vehicle_id,
                            origin,
                            destination,
                            dispatch_time,
                            shipment_status
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        RETURNING shipment_id;
                        """,
                        (
                            shipment["shipment_code"],
                            medicine[0],
                            vehicle[0],
                            shipment["origin"],
                            shipment["destination"],
                            parse_timestamp(shipment["dispatch_time"]),
                            shipment["shipment_status"]
                        )
                    )

                    shipment_id = cursor.fetchone()[0]

                    shipment_ids[shipment["shipment_code"]] = shipment_id
                    inserted_count += 1

        logger.info(
            "Shipment insertion completed. New shipments inserted: %d",
            inserted_count
        )
        logger.info(
            "Existing shipments skipped: %d",
            skipped_count
        )

    except psycopg.Error:
        logger.exception("Database error during shipment insertion")
        raise

    logger.info(
        "Shipment insertion summary: received=%d, inserted=%d, skipped=%d",
        len(shipments),
        inserted_count,
        skipped_count
    )

    return shipment_ids


def insert_raw_readings(shipments):
    """Insert sensor readings into the raw readings table."""

    logger.info("Starting raw sensor reading insertion")

    inserted_count = 0
    skipped_count = 0

    try:
        with get_connection() as connection:
            with connection.cursor() as cursor:

                for shipment in shipments:

                    cursor.execute(
                        """
                        SELECT shipment_id
                        FROM shipments
                        WHERE shipment_code = %s;
                        """,
                        (shipment["shipment_code"],)
                    )

                    result = cursor.fetchone()

                    if not result:
                        raise ValueError(
                            f"Shipment not found: {shipment['shipment_code']}"
                        )

                    shipment_id = result[0]

                    for reading in shipment.get("readings", []):

                        recorded_at = parse_timestamp(
                            reading["recorded_at"]
                        )

                        cursor.execute(
                            """
                            SELECT raw_reading_id
                            FROM sensor_readings_raw
                            WHERE shipment_id = %s
                              AND recorded_at IS NOT DISTINCT FROM %s
                              AND temperature_c IS NOT DISTINCT FROM %s
                              AND humidity_percent IS NOT DISTINCT FROM %s
                              AND latitude IS NOT DISTINCT FROM %s
                              AND longitude IS NOT DISTINCT FROM %s;
                            """,
                            (
                                shipment_id,
                                recorded_at,
                                reading["temperature_c"],
                                reading["humidity_percent"],
                                reading["latitude"],
                                reading["longitude"]
                            )
                        )

                        if cursor.fetchone():
                            skipped_count += 1

                            logger.debug(
                                "Duplicate raw sensor reading skipped for shipment: %s",
                                shipment["shipment_code"]
                            )
                            continue

                        cursor.execute(
                            """
                            INSERT INTO sensor_readings_raw (
                                shipment_id,
                                temperature_c,
                                humidity_percent,
                                latitude,
                                longitude,
                                recorded_at,
                                raw_payload
                            )
                            VALUES (%s, %s, %s, %s, %s, %s, %s::jsonb);
                            """,
                            (
                                shipment_id,
                                reading["temperature_c"],
                                reading["humidity_percent"],
                                reading["latitude"],
                                reading["longitude"],
                                recorded_at,
                                json.dumps(reading)
                            )
                        )

                        inserted_count += 1

        logger.info(
            "Raw sensor reading insertion completed. New readings inserted: %d",
            inserted_count
        )
        logger.info(
            "Existing raw sensor readings skipped: %d",
            skipped_count
        )

    except psycopg.Error:
        logger.exception("Database error during raw sensor reading insertion")
        raise

    logger.info(
        "Raw sensor reading summary: inserted=%d, skipped=%d, total=%d",
        inserted_count,
        skipped_count,
        inserted_count + skipped_count
    )


def fetch_raw_readings():
    """Fetch raw sensor readings from PostgreSQL."""

    logger.info("Fetching raw sensor readings from database")

    try:
        with get_connection() as connection:
            with connection.cursor() as cursor:

                cursor.execute(
                    """
                    SELECT
                        raw_reading_id,
                        shipment_id,
                        sensor_id,
                        temperature_c,
                        humidity_percent,
                        latitude,
                        longitude,
                        recorded_at
                    FROM sensor_readings_raw
                    ORDER BY raw_reading_id;
                    """
                )

                columns = [
                    description.name
                    for description in cursor.description
                ]

                rows = cursor.fetchall()

                raw_readings = [
                    dict(zip(columns, row))
                    for row in rows
                ]

        logger.info(
            "Successfully fetched %d raw sensor readings",
            len(raw_readings)
        )

        return raw_readings

    except psycopg.Error:
        logger.exception("Database error while fetching raw sensor readings")
        raise


def insert_cleaned_readings():
    """Clean raw sensor readings and insert valid records."""

    logger.info("Starting sensor reading cleaning and insertion")

    # Fetch raw readings
    raw_readings = fetch_raw_readings()

    # Clean and validate readings
    cleaned_readings, rejected_readings = clean_readings(raw_readings)

    logger.info(
        "Sensor reading cleaning completed. Valid: %d, Rejected: %d",
        len(cleaned_readings),
        len(rejected_readings)
    )

    inserted_count = 0

    try:
        # Insert cleaned readings
        with get_connection() as connection:
            with connection.cursor() as cursor:

                for reading in cleaned_readings:

                    cursor.execute(
                        """
                        INSERT INTO sensor_readings_cleaned (
                            raw_reading_id,
                            shipment_id,
                            sensor_id,
                            temperature_c,
                            humidity_percent,
                            latitude,
                            longitude,
                            recorded_at
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (raw_reading_id) DO NOTHING;
                        """,
                        (
                            reading["raw_reading_id"],
                            reading["shipment_id"],
                            reading.get("sensor_id"),
                            reading["temperature_c"],
                            reading.get("humidity_percent"),
                            reading.get("latitude"),
                            reading.get("longitude"),
                            reading["recorded_at"]
                        )
                    )

                    if cursor.rowcount == 1:
                        inserted_count += 1

        skipped_count = len(cleaned_readings) - inserted_count

        logger.info(
            "Cleaned readings insertion completed. New readings inserted: %d",
            inserted_count
        )
        logger.info(
            "Existing cleaned readings skipped: %d",
            skipped_count
        )

    except psycopg.Error:
        logger.exception("Database error during cleaned readings insertion")
        raise

    logger.info(
        "Cleaned readings summary: raw=%d, valid=%d, rejected=%d, inserted=%d, skipped=%d",
        len(raw_readings),
        len(cleaned_readings),
        len(rejected_readings),
        inserted_count,
        skipped_count
    )

    return inserted_count, rejected_readings


def main():
    """Run the complete database insertion process."""

    configure_logging()

    logger.info("Starting PostgreSQL data insertion process")

    try:
        shipments = load_generated_shipments()

        insert_shipments(shipments)
        insert_raw_readings(shipments)
        insert_cleaned_readings()

        logger.info("Database insertion completed successfully")

    except FileNotFoundError:
        logger.exception("Generated shipment data file error")

    except json.JSONDecodeError:
        logger.exception("Invalid JSON data encountered")

    except ValueError:
        logger.exception("Data validation error during database insertion")

    except psycopg.OperationalError:
        logger.exception("Database connection failed")

    except psycopg.Error:
        logger.exception("Database operation failed")

    except Exception:
        logger.exception("Unexpected error during database insertion")


if __name__ == "__main__":
    main()
