
import random
import json

from datetime import datetime, timedelta, timezone
from pathlib import Path

import config


def generate_gps_coordinates(route, reading_number):
    """
    Generate GPS coordinates along the selected shipment route.
    """

    total_readings = config.READINGS_PER_SHIPMENT

    progress = reading_number / max(total_readings - 1, 1)

    latitude = (
        route["start_lat"]
        + progress * (route["end_lat"] - route["start_lat"])
    )

    longitude = (
        route["start_lon"]
        + progress * (route["end_lon"] - route["start_lon"])
    )

    return round(latitude, 6), round(longitude, 6)


def generate_shipment(shipment_number):
    """
    Generate one pharmaceutical shipment with sensor readings.
    """

    medicine = random.choice(config.MEDICINES)
    route = random.choice(config.ROUTES)

    shipment_code = f"SHP{shipment_number:03d}"
    vehicle_code = f"VEH{random.randint(1, 3):03d}"

    dispatch_time = datetime.now(timezone.utc)

    shipment = {
        "shipment_code": shipment_code,
        "medicine_code": medicine["medicine_code"],
        "medicine_name": medicine["medicine_name"],
        "vehicle_code": vehicle_code,
        "origin": route["origin"],
        "destination": route["destination"],
        "shipment_status": random.choice(
            ["Created", "Dispatched", "In Transit"]
        ),
        "dispatch_time": dispatch_time.isoformat(),
        "readings": []
    }

    # Generate sensor readings
    for reading_number in range(config.READINGS_PER_SHIPMENT):

        # Simulate occasional temperature breaches
        if random.random() < 0.15:
            temperature = round(
                random.uniform(
                    max(
                        medicine["max_temperature"] + 0.1,
                        config.BREACH_MIN_TEMPERATURE
                    ),
                    config.BREACH_MAX_TEMPERATURE
                ),
                2
            )
        else:
            temperature = round(
                random.uniform(
                    medicine["min_temperature"],
                    medicine["max_temperature"]
                ),
                2
            )

        # Generate humidity
        humidity = round(
            random.uniform(
                config.MIN_HUMIDITY,
                config.MAX_HUMIDITY
            ),
            2
        )

        # Generate GPS coordinates along the route
        latitude, longitude = generate_gps_coordinates(
            route,
            reading_number
        )

        # Generate readings at five-minute intervals
        recorded_at = dispatch_time + timedelta(
            minutes=5 * reading_number
        )

        reading = {
            "temperature_c": temperature,
            "humidity_percent": humidity,
            "latitude": latitude,
            "longitude": longitude,
            "recorded_at": recorded_at.isoformat()
        }

        shipment["readings"].append(reading)

    return shipment


def generate_all_shipments():
    """
    Generate multiple pharmaceutical shipments.
    """

    shipments = []

    for i in range(1, config.NUM_SHIPMENTS + 1):
        shipment = generate_shipment(i)
        shipments.append(shipment)

    return shipments


def main():

    shipments = generate_all_shipments()

    # Display generated shipment data
    print(json.dumps(shipments, indent=4))

    # Save generated data to JSON
    output_file = Path(__file__).with_name(
        "generated_shipments.json"
    )

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(shipments, file, indent=4)

    total_readings = sum(
        len(shipment["readings"])
        for shipment in shipments
    )

    print("\nGeneration completed successfully!")
    print(f"Total shipments: {len(shipments)}")
    print(f"Total sensor readings: {total_readings}")
    print(f"Output saved to: {output_file}")


if __name__ == "__main__":
    main()
