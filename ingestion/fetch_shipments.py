
import os
import logging
import requests

from utils.logging_config import configure_logging

logger = logging.getLogger(__name__)

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")


def fetch_all_shipments():
    """Fetch all shipment data from the FastAPI endpoint."""

    logger.info("Fetching shipment data from API: %s", API_URL)

    try:
        response = requests.get(
            f"{API_URL}/shipments",
            timeout=10
        )

        response.raise_for_status()

        data = response.json()
        shipments = data.get("shipments", [])

        logger.info(
            "Shipment data fetched successfully. Total shipments: %d",
            len(shipments)
        )

        return shipments

    except requests.exceptions.Timeout:
        logger.exception("Shipment API request timed out")
        raise

    except requests.exceptions.HTTPError:
        logger.exception("Shipment API returned an HTTP error")
        raise

    except requests.exceptions.ConnectionError:
        logger.exception("Unable to connect to shipment API")
        raise

    except requests.exceptions.RequestException:
        logger.exception("Shipment API request failed")
        raise


def extract_sensor_readings(shipments):
    """Extract sensor readings from all shipments."""

    logger.info("Starting sensor reading extraction")

    all_readings = []

    for shipment in shipments:
        shipment_code = shipment["shipment_code"]

        for reading in shipment.get("readings", []):
            sensor_record = {
                "shipment_code": shipment_code,
                "medicine_code": shipment["medicine_code"],
                "vehicle_code": shipment["vehicle_code"],
                "temperature_c": reading["temperature_c"],
                "humidity_percent": reading["humidity_percent"],
                "latitude": reading["latitude"],
                "longitude": reading["longitude"],
                "recorded_at": reading["recorded_at"]
            }

            all_readings.append(sensor_record)

    logger.info(
        "Sensor reading extraction completed. Total readings extracted: %d",
        len(all_readings)
    )

    return all_readings


def main():
    """Run the shipment data ingestion process."""

    configure_logging()
    logger.info("Starting shipment data ingestion")

    try:
        shipments = fetch_all_shipments()

        if not shipments:
            logger.warning("No shipment data available. Ingestion stopped.")
            return

        sensor_readings = extract_sensor_readings(shipments)

        logger.info("Ingestion completed successfully")
        logger.info("Total shipments fetched: %d", len(shipments))
        logger.info(
            "Total sensor readings extracted: %d",
            len(sensor_readings)
        )

        if sensor_readings:
            print("\nSample sensor reading:")
            print(sensor_readings[0])

    except requests.exceptions.RequestException:
        logger.exception("Shipment ingestion failed due to an API error")
        raise


if __name__ == "__main__":
    main()
