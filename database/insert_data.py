
import json
import sys
import psycopg
from pathlib import Path
from datetime import datetime

# Allow importing connection.py from this folder
sys.path.insert(0, str(Path(__file__).resolve().parent))

from connection import get_connection


PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_FILE = (
    PROJECT_ROOT
    / "data-generator"
    / "generated_shipments.json"
)


def load_generated_shipments():
    """Load shipment data from the generated JSON file."""

    if not DATA_FILE.exists():
        raise FileNotFoundError(
            "Generated shipment data not found. "
            "Run the data generator first."
        )

    with open(DATA_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def parse_timestamp(value):
    """Convert ISO timestamp strings into Python datetime objects."""

    if not value:
        return None

    return datetime.fromisoformat(
        value.replace("Z", "+00:00")
    ).replace(tzinfo=None)


def insert_shipments(shipments):
    """Insert shipment records and return their database IDs."""

    inserted_count = 0
    skipped_count = 0
    shipment_ids = {}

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

    print("\nSHIPMENT INSERTION SUMMARY")
    print("--------------------------")
    print(f"Total shipments received: {len(shipments)}")
    print(f"New shipments inserted: {inserted_count}")
    print(f"Existing shipments skipped: {skipped_count}")

    return shipment_ids


def insert_raw_readings(shipments):
    """Insert sensor readings into the raw readings table."""

    inserted_count = 0
    skipped_count = 0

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

                    # Check whether this reading already exists.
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

    print("\nRAW SENSOR READING INSERTION SUMMARY")
    print("------------------------------------")
    print(f"New readings inserted: {inserted_count}")
    print(f"Existing readings skipped: {skipped_count}")
    print(
        f"Total readings processed: "
        f"{inserted_count + skipped_count}"
    )



def main():
    print("\nStarting PostgreSQL data insertion...\n")

    try:
        shipments = load_generated_shipments()

        insert_shipments(shipments)
        insert_raw_readings(shipments)

        print("\nDatabase insertion completed successfully!")

    except FileNotFoundError as error:
        print(f"File error: {error}")

    except json.JSONDecodeError as error:
        print(f"Invalid JSON data: {error}")

    except ValueError as error:
        print(f"Data validation error: {error}")

    except psycopg.OperationalError as error:
        print(f"Database connection failed: {error}")

    except psycopg.Error as error:
        print(f"Database operation failed: {error}")


if __name__ == "__main__":
    main()
