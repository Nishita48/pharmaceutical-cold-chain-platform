
import os
import requests

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")


def fetch_all_shipments():
    """Fetch all shipment records from the FastAPI endpoint."""

    url = f"{API_URL}/shipments"

    try:
        response = requests.get(url, timeout=10)

        # Raise an error if the API returns an unsuccessful status
        response.raise_for_status()

        data = response.json()

        shipments = data.get("shipments", [])

        print("Shipment data fetched successfully!")
        print(f"Total shipments received: {len(shipments)}")

        return shipments

    except requests.exceptions.ConnectionError:
        print("Error: Could not connect to FastAPI.")
        print("Make sure the FastAPI server is running.")
        return []

    except requests.exceptions.Timeout:
        print("Error: API request timed out.")
        return []

    except requests.exceptions.HTTPError as error:
        print(f"HTTP error occurred: {error}")
        return []

    except requests.exceptions.RequestException as error:
        print(f"Request failed: {error}")
        return []


def extract_sensor_readings(shipments):
    """Extract sensor readings from all shipments."""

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

    return all_readings


def main():
    """Run the shipment data ingestion process."""

    print("\nStarting shipment data ingestion...\n")

    # Step 1: Fetch shipments from FastAPI
    shipments = fetch_all_shipments()

    if not shipments:
        print("No shipment data available. Ingestion stopped.")
        return

    # Step 2: Extract sensor readings
    sensor_readings = extract_sensor_readings(shipments)

    print("\nIngestion completed successfully!")
    print(f"Total shipments fetched: {len(shipments)}")
    print(f"Total sensor readings extracted: {len(sensor_readings)}")

    # Display one sample record
    if sensor_readings:
        print("\nSample sensor reading:")
        print(sensor_readings[0])


if __name__ == "__main__":
    main()
