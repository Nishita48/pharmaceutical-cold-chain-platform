
import logging
from datetime import timedelta

from database.connection import get_connection
from monitoring.ml_data_provider import fetch_recent_shipment_readings
from ml.live_prediction_service import prediction_service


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


def predict_shipment_risks(monitored_readings):
    """
    Generate one ML prediction per shipment using its
    latest 12 cleaned sensor readings.

    ML predictions are kept separate from actual
    temperature breach classifications.
    """

    shipment_details = {}

    for reading in monitored_readings:
        shipment_id = reading["shipment_id"]

        shipment_details[shipment_id] = {
            "shipment_code": reading["shipment_code"],
            "medicine_code": reading["medicine_code"]
        }

    predictions = []

    for shipment_id, details in shipment_details.items():

        try:
            recent_readings = fetch_recent_shipment_readings(
                shipment_id,
                limit=12
            )

            result = prediction_service.predict(recent_readings)

            prediction = {
                "shipment_id": shipment_id,
                "shipment_code": details["shipment_code"],
                "medicine_code": details["medicine_code"],
                **result
            }

            predictions.append(prediction)

            logger.info(
                "ML prediction for %s: %s (probability: %.4f)",
                details["shipment_code"],
                result["prediction_status"],
                result["breach_probability"]
            )

        except Exception:
            logger.exception(
                "ML prediction failed for shipment %s",
                details["shipment_code"]
            )

            predictions.append({
                "shipment_id": shipment_id,
                "shipment_code": details["shipment_code"],
                "medicine_code": details["medicine_code"],
                "prediction_status": "ERROR",
                "error": "Prediction could not be generated."
            })

    return predictions


def main():
    """Run temperature monitoring and ML early-warning prediction."""

    logger.info("Starting temperature monitoring")

    readings = fetch_cleaned_readings()

    monitored_readings = monitor_temperature(readings)

    excursions = detect_temperature_excursions(
        monitored_readings
    )

    # Run one ML prediction for each shipment.
    ml_predictions = predict_shipment_risks(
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

    early_warning_count = sum(
        1 for prediction in ml_predictions
        if prediction["prediction_status"] == "EARLY_WARNING"
    )

    ml_normal_count = sum(
        1 for prediction in ml_predictions
        if prediction["prediction_status"] == "NORMAL"
    )

    ml_error_count = sum(
        1 for prediction in ml_predictions
        if prediction["prediction_status"] == "ERROR"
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

    print("\nML EARLY WARNING SUMMARY")
    print("=" * 45)
    print("Shipments evaluated:", len(ml_predictions))
    print("Early warnings:", early_warning_count)
    print("Predicted normal:", ml_normal_count)
    print("Prediction errors:", ml_error_count)
    print("Prediction horizon: 30 minutes")
    print("Prediction threshold: 0.43")

    for prediction in ml_predictions:

        if prediction["prediction_status"] == "ERROR":
            print(
                f"\n{prediction['shipment_code']}: "
                "Prediction failed"
            )
            continue

        print(
            f"\n{prediction['shipment_code']} "
            f"({prediction['medicine_code']})"
        )

        print(
            "Status:",
            prediction["prediction_status"]
        )

        print(
            "Breach probability:",
            f"{prediction['breach_probability']:.2%}"
        )

    print("\nTemperature monitoring completed.")


if __name__ == "__main__":
    main()
