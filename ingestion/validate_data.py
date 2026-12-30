
import logging
import math
from datetime import datetime

from database.temperature_thresholds import (
    get_all_medicine_thresholds,
    get_medicine_thresholds
)
from ingestion.fetch_shipments import (
    fetch_all_shipments,
    extract_sensor_readings
)


logger = logging.getLogger(__name__)


REQUIRED_FIELDS = [
    "shipment_code",
    "medicine_code",
    "vehicle_code",
    "temperature_c",
    "humidity_percent",
    "latitude",
    "longitude",
    "recorded_at"
]


def load_medicine_limits():
    """
    Retrieve all medicine temperature limits from PostgreSQL once
    and store them in a dictionary for batch validation.
    """
    medicines = get_all_medicine_thresholds()

    medicine_limits = {}

    for medicine in medicines:
        medicine_limits[medicine["medicine_code"]] = (
            medicine["min_temperature_c"],
            medicine["max_temperature_c"]
        )

    logger.info(
        "Loaded temperature thresholds for %s medicines",
        len(medicine_limits)
    )

    return medicine_limits


def get_medicine_limits(medicine_code, medicine_limits=None):
    """
    Retrieve limits from the preloaded dictionary.

    If no dictionary is supplied, retrieve the individual medicine
    from PostgreSQL. Batch validation always supplies the dictionary.
    """
    if medicine_limits is not None:
        return medicine_limits.get(medicine_code)

    try:
        medicine = get_medicine_thresholds(medicine_code)

        return (
            medicine["min_temperature_c"],
            medicine["max_temperature_c"]
        )

    except ValueError:
        logger.warning("Unknown medicine code: %s", medicine_code)
        return None


def validate_reading(reading, medicine_limits=None):
    errors = []

    # Check required fields
    for field in REQUIRED_FIELDS:
        if field not in reading or reading[field] is None:
            errors.append(f"Missing field: {field}")

    if errors:
        return False, errors, reading

    # Check identifiers
    for field in ["shipment_code", "medicine_code", "vehicle_code"]:
        if not isinstance(reading[field], str) or not reading[field].strip():
            errors.append(f"Invalid {field}")

    # Check numeric fields
    numeric_fields = [
        "temperature_c",
        "humidity_percent",
        "latitude",
        "longitude"
    ]

    for field in numeric_fields:
        value = reading[field]

        if isinstance(value, bool) or not isinstance(value, (int, float)):
            errors.append(f"{field} must be numeric")

        elif not math.isfinite(value):
            errors.append(f"{field} must be a finite number")

    if errors:
        return False, errors, reading

    # Check humidity range
    if not 0 <= reading["humidity_percent"] <= 100:
        errors.append("Humidity must be between 0 and 100")

    # Check GPS coordinates
    if not -90 <= reading["latitude"] <= 90:
        errors.append("Invalid latitude")

    if not -180 <= reading["longitude"] <= 180:
        errors.append("Invalid longitude")

    # Check timestamp
    try:
        if not isinstance(reading["recorded_at"], str):
            raise TypeError("Timestamp must be a string")

        datetime.fromisoformat(
            reading["recorded_at"].replace("Z", "+00:00")
        )

    except (ValueError, TypeError):
        errors.append("Invalid timestamp format")

    # Check medicine-specific temperature limits
    limits = get_medicine_limits(
        reading["medicine_code"],
        medicine_limits
    )

    if limits is None:
        errors.append("Unknown medicine code")

    if errors:
        return False, errors, reading

    min_temp, max_temp = limits

    # Temperature breaches are valid sensor records
    if not min_temp <= reading["temperature_c"] <= max_temp:
        reading["temperature_status"] = "BREACH"
    else:
        reading["temperature_status"] = "NORMAL"

    return True, [], reading


def validate_all_readings(readings):
    valid_readings = []
    invalid_readings = []

    # Load all medicine thresholds only once for this batch
    medicine_limits = load_medicine_limits()

    for reading in readings:
        is_valid, errors, checked_reading = validate_reading(
            reading.copy(),
            medicine_limits
        )

        if is_valid:
            valid_readings.append(checked_reading)

        else:
            invalid_readings.append({
                "reading": checked_reading,
                "errors": errors
            })

    return valid_readings, invalid_readings


def main():
    print("\nStarting data validation...\n")

    shipments = fetch_all_shipments()

    if not shipments:
        print("No shipment data available.")
        return

    readings = extract_sensor_readings(shipments)

    valid_readings, invalid_readings = validate_all_readings(readings)

    breach_count = sum(
        1 for reading in valid_readings
        if reading["temperature_status"] == "BREACH"
    )

    normal_count = len(valid_readings) - breach_count

    print("\nDATA VALIDATION SUMMARY")
    print("-----------------------")
    print(f"Total readings: {len(readings)}")
    print(f"Valid readings: {len(valid_readings)}")
    print(f"Invalid readings: {len(invalid_readings)}")
    print(f"Normal temperature readings: {normal_count}")
    print(f"Temperature breaches: {breach_count}")

    if invalid_readings:
        print("\nSample invalid reading:")
        print(invalid_readings[0])

    if breach_count:
        print("\nSample temperature breach:")

        for reading in valid_readings:
            if reading["temperature_status"] == "BREACH":
                print(reading)
                break

    print("\nData validation completed.")


if __name__ == "__main__":
    main()
