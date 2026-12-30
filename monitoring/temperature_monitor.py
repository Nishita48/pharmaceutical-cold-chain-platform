
import logging

from database.connection import get_connection


logger = logging.getLogger(__name__)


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


def main():
    """Run the temperature monitoring process."""

    logger.info("Starting temperature monitoring")

    readings = fetch_cleaned_readings()

    monitored_readings = monitor_temperature(readings)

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

    if lower_breach_count or upper_breach_count:
        print("\nSample temperature violation:")

        for reading in monitored_readings:
            if reading["temperature_status"] == "BREACH":
                print(reading)
                break

    print("\nTemperature monitoring completed.")


if __name__ == "__main__":
    main()
