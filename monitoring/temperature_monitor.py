
import logging
from datetime import timedelta

from database.connection import get_connection


logger = logging.getLogger(__name__)

MAX_EXCURSION_GAP_MINUTES = 5
PROLONGED_VIOLATION_THRESHOLD_MINUTES = 15


def fetch_cleaned_readings():
    """
    Retrieve cleaned sensor readings along with shipment
    information and medicine-specific temperature thresholds.
    """

    query = """
        SELECT
            cr.reading_id,
            cr.shipment_id,
            s.shipment_code,
            m.medicine_code,
            cr.temperature_c,
            cr.recorded_at,
            m.min_temperature_c,
            m.max_temperature_c

        FROM sensor_readings_cleaned cr

        JOIN shipments s
            ON cr.shipment_id = s.shipment_id

        JOIN medicines m
            ON s.medicine_id = m.medicine_id

        ORDER BY cr.recorded_at ASC;
    """

    connection = None

    try:
        connection = get_connection()

        with connection.cursor() as cursor:
            cursor.execute(query)
            rows = cursor.fetchall()

        readings = []

        for row in rows:
            readings.append({
                "reading_id": row[0],
                "shipment_id": row[1],
                "shipment_code": row[2],
                "medicine_code": row[3],
                "temperature_c": float(row[4]),
                "recorded_at": row[5],
                "min_temperature_c": float(row[6]),
                "max_temperature_c": float(row[7])
            })

        logger.info(
            "Retrieved %d cleaned sensor readings for monitoring",
            len(readings)
        )

        return readings

    except Exception:
        logger.exception(
            "Failed to retrieve cleaned sensor readings"
        )
        raise

    finally:
        if connection is not None:
            connection.close()


def monitor_temperature(readings):
    """
    Monitor cleaned sensor readings against medicine-specific
    temperature thresholds.

    Returns classified readings.
    """

    monitored_readings = []

    normal_count = 0
    lower_breach_count = 0
    upper_breach_count = 0

    for reading in readings:

        temperature = reading["temperature_c"]
        minimum = reading["min_temperature_c"]
        maximum = reading["max_temperature_c"]

        monitored_reading = reading.copy()

        if temperature < minimum:
            monitored_reading["temperature_status"] = "BREACH"
            monitored_reading["breach_type"] = "LOWER_BREACH"
            lower_breach_count += 1

        elif temperature > maximum:
            monitored_reading["temperature_status"] = "BREACH"
            monitored_reading["breach_type"] = "UPPER_BREACH"
            upper_breach_count += 1

        else:
            monitored_reading["temperature_status"] = "NORMAL"
            monitored_reading["breach_type"] = None
            normal_count += 1

        monitored_readings.append(monitored_reading)

    logger.info(
        "Temperature monitoring completed. Total: %d, Normal: %d, "
        "Lower breaches: %d, Upper breaches: %d",
        len(monitored_readings),
        normal_count,
        lower_breach_count,
        upper_breach_count
    )

    return monitored_readings


def classify_excursion_duration(excursion):
    """
    Classify an excursion based on its duration.

    An excursion lasting 15 minutes or more is PROLONGED.
    An excursion lasting less than 15 minutes is SHORT.
    """

    if (
        excursion["duration_minutes"]
        >= PROLONGED_VIOLATION_THRESHOLD_MINUTES
    ):
        return "PROLONGED"

    return "SHORT"


def detect_temperature_excursions(monitored_readings):
    """
    Group consecutive temperature breaches into excursion events.

    A new excursion starts when:
    - A breach follows a normal reading.
    - The breach direction changes.
    - The time gap between breached readings exceeds 5 minutes.

    A normal reading ends the current excursion.
    """

    excursions = []

    readings_by_shipment = {}

    for reading in monitored_readings:
        shipment_id = reading["shipment_id"]

        readings_by_shipment.setdefault(
            shipment_id, []
        ).append(reading)

    for shipment_id, readings in readings_by_shipment.items():

        readings.sort(key=lambda item: item["recorded_at"])

        current_excursion = None

        for reading in readings:

            if reading["temperature_status"] == "NORMAL":

                if current_excursion is not None:
                    current_excursion["violation_duration_status"] = (
                        classify_excursion_duration(current_excursion)
                    )
                    excursions.append(current_excursion)
                    current_excursion = None

                continue

            breach_type = reading["breach_type"]
            recorded_at = reading["recorded_at"]
            temperature = reading["temperature_c"]

            if current_excursion is not None:

                previous_time = current_excursion["end_time"]

                time_gap = recorded_at - previous_time

                same_breach_type = (
                    current_excursion["breach_type"] == breach_type
                )

                within_time_gap = (
                    time_gap <= timedelta(
                        minutes=MAX_EXCURSION_GAP_MINUTES
                    )
                )

                if not same_breach_type or not within_time_gap:
                    current_excursion["violation_duration_status"] = (
                        classify_excursion_duration(current_excursion)
                    )
                    excursions.append(current_excursion)
                    current_excursion = None

            if current_excursion is None:

                current_excursion = {
                    "shipment_id": shipment_id,
                    "shipment_code": reading["shipment_code"],
                    "medicine_code": reading["medicine_code"],
                    "breach_type": breach_type,
                    "start_time": recorded_at,
                    "end_time": recorded_at,
                    "duration_minutes": 0.0,
                    "reading_count": 1,
                    "min_temperature_c": temperature,
                    "max_temperature_c": temperature
                }

            else:

                current_excursion["end_time"] = recorded_at

                current_excursion["duration_minutes"] = (
                    recorded_at -
                    current_excursion["start_time"]
                ).total_seconds() / 60

                current_excursion["reading_count"] += 1

                current_excursion["min_temperature_c"] = min(
                    current_excursion["min_temperature_c"],
                    temperature
                )

                current_excursion["max_temperature_c"] = max(
                    current_excursion["max_temperature_c"],
                    temperature
                )

        if current_excursion is not None:
            current_excursion["violation_duration_status"] = (
                classify_excursion_duration(current_excursion)
            )
            excursions.append(current_excursion)

    excursions.sort(key=lambda item: item["start_time"])

    logger.info(
        "Temperature excursion detection completed. "
        "Total excursions: %d",
        len(excursions)
    )

    return excursions


def main():
    """Run the temperature monitoring process."""

    logger.info("Starting temperature monitoring")

    readings = fetch_cleaned_readings()

    monitored_readings = monitor_temperature(readings)

    excursions = detect_temperature_excursions(
        monitored_readings
    )

    normal_count = sum(
        1 for reading in monitored_readings
        if reading["temperature_status"] == "NORMAL"
    )

    lower_breach_count = sum(
        1 for reading in monitored_readings
        if reading["breach_type"] == "LOWER_BREACH"
    )

    upper_breach_count = sum(
        1 for reading in monitored_readings
        if reading["breach_type"] == "UPPER_BREACH"
    )

    short_excursion_count = sum(
        1 for excursion in excursions
        if excursion["violation_duration_status"] == "SHORT"
    )

    prolonged_excursion_count = sum(
        1 for excursion in excursions
        if excursion["violation_duration_status"] == "PROLONGED"
    )

    print("\nTEMPERATURE MONITORING SUMMARY")
    print("=" * 45)
    print("Total readings:", len(monitored_readings))
    print("Normal readings:", normal_count)
    print("Lower temperature breaches:", lower_breach_count)
    print("Upper temperature breaches:", upper_breach_count)
    print(
        "Total breaches:",
        lower_breach_count + upper_breach_count
    )

    print("\nTEMPERATURE EXCURSION SUMMARY")
    print("=" * 45)
    print("Total excursions:", len(excursions))
    print("Short excursions:", short_excursion_count)
    print("Prolonged excursions:", prolonged_excursion_count)

    if excursions:
        print("\nSample excursion:")
        print(excursions[0])

    print("\nTemperature monitoring completed.")


if __name__ == "__main__":
    main()
