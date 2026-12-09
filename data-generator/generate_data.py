
import random
import json

from faker import Faker
from datetime import datetime, timedelta, timezone
from pathlib import Path

import config


# Initialize Faker
fake = Faker()


def generate_shipment(shipment_number):
    """
    Generate details for one pharmaceutical shipment.
    """

    medicine = random.choice(config.MEDICINES)
    route = random.choice(config.ROUTES)

    shipment_code = f"SHP{shipment_number:03d}"
    vehicle_code = f"VEH{random.randint(1, 3):03d}"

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
        "dispatch_time": datetime.now(timezone.utc).isoformat(),
        "readings": []
    }

    # Generate sensor readings for this shipment
    for reading_number in range(config.READINGS_PER_SHIPMENT):

        # Occasionally simulate a temperature breach
        if random.random() < 0.15:
            temperature = round(
                random.uniform(
                    config.BREACH_MIN_TEMPERATURE,
                    config.BREACH_MAX_TEMPERATURE
                ), 2
            )
        else:
            temperature = round(
                random.uniform(
                    medicine["min_temperature"],
                    medicine["max_temperature"]
                ), 2
            )

        humidity = round(
            random.uniform(
                config.MIN_HUMIDITY,
                config.MAX_HUMIDITY
            ), 2
        )

        # Generate timestamps at 5-minute intervals
        recorded_at = (
            datetime.now(timezone.utc)
            - timedelta(minutes=5 * (config.READINGS_PER_SHIPMENT - reading_number - 1))
        )

        reading = {
            "temperature_c": temperature,
            "humidity_percent": humidity,
            "latitude": float(fake.latitude()),
            "longitude": float(fake.longitude()),
            "recorded_at": recorded_at.isoformat()
        }

        shipment["readings"].append(reading)

    return shipment


def generate_all_shipments():
    """
    Generate multiple shipments.
    """

    shipments = []

    for i in range(1, config.NUM_SHIPMENTS + 1):
        shipment = generate_shipment(i)
        shipments.append(shipment)

    return shipments


def main():

    shipments = generate_all_shipments()

    # Display generated data
    print(json.dumps(shipments, indent=4))

    # Save generated data to a JSON file
    output_file = Path(__file__).with_name("generated_shipments.json")

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(shipments, file, indent=4)

    print(f"\nSuccessfully generated {len(shipments)} shipments.")
    print(f"Output saved to: {output_file}")


if __name__ == "__main__":
    main()
