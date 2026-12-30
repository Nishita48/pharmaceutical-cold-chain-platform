
import random
import json

from datetime import datetime, timedelta, timezone
from pathlib import Path

from faker import Faker

import config


fake = Faker("en_IN")


def generate_gps_coordinates(route, reading_number):
    """Generate GPS coordinates along the selected shipment route."""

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


def select_temperature_scenario():
    """Select a temperature scenario for a shipment."""

    scenarios = list(config.TEMPERATURE_SCENARIOS.keys())
    probabilities = list(config.TEMPERATURE_SCENARIOS.values())

    return random.choices(
        scenarios,
        weights=probabilities,
        k=1
    )[0]


def generate_temperature_readings(medicine, scenario):
    """
    Generate continuous temperature readings with an event
    and recovery phase where applicable.
    """

    minimum = medicine["min_temperature"]
    maximum = medicine["max_temperature"]

    midpoint = (minimum + maximum) / 2

    temperature = random.uniform(
        minimum + 0.5,
        maximum - 0.5
    )

    total = config.READINGS_PER_SHIPMENT

    temperatures = []

    # Choose a variable event start and duration.
    event_start = random.randint(30, 150)
    event_duration = random.randint(12, 30)
    event_end = min(event_start + event_duration, total - 1)

    direction = random.choice(["warming", "cooling"])

    # Choose an excursion target.
    if direction == "warming":
        target = random.uniform(
            maximum + 0.5,
            min(config.BREACH_MAX_TEMPERATURE, maximum + 3.0)
        )
    else:
        target = random.uniform(
            max(config.BREACH_MIN_TEMPERATURE, minimum - 3.0),
            minimum - 0.5
        )

    for i in range(total):

        noise = random.uniform(-0.10, 0.10)

        if scenario == "normal":

            temperature += (
                (midpoint - temperature) * 0.08
                + noise
            )

            temperature = max(
                minimum + 0.2,
                min(maximum - 0.2, temperature)
            )

        elif scenario in ("gradual_warming", "gradual_cooling"):

            if scenario == "gradual_warming":
                event_direction = "warming"
            else:
                event_direction = "cooling"

            if event_start <= i < event_end:

                if event_direction == "warming":
                    temperature += random.uniform(0.08, 0.18)
                else:
                    temperature -= random.uniform(0.08, 0.18)

            elif i >= event_end:

                temperature += (midpoint - temperature) * 0.10 + noise

            else:
                temperature += noise

        elif scenario == "sudden_excursion":

            if event_start <= i < event_end:

                if direction == "warming":
                    temperature += random.uniform(0.5, 1.0)
                else:
                    temperature -= random.uniform(0.5, 1.0)

            elif i >= event_end:

                temperature += (midpoint - temperature) * 0.18 + noise

            else:
                temperature += noise

        temperature = max(
            config.BREACH_MIN_TEMPERATURE,
            min(config.BREACH_MAX_TEMPERATURE, temperature)
        )

        temperatures.append(round(temperature, 2))

    return temperatures


def generate_shipment(shipment_number):
    """Generate shipment details and sensor readings."""

    medicine = random.choice(config.MEDICINES)
    route = random.choice(config.ROUTES)

    shipment_code = f"SHP{shipment_number:03d}"
    vehicle_code = f"VEH{random.randint(1, 3):03d}"

    dispatch_time = datetime.now(timezone.utc)

    scenario = select_temperature_scenario()

    temperatures = generate_temperature_readings(
        medicine,
        scenario
    )

    shipment = {
        "shipment_code": shipment_code,
        "medicine_code": medicine["medicine_code"],
        "medicine_name": medicine["medicine_name"],
        "vehicle_code": vehicle_code,
        "carrier_name": fake.company(),
        "driver_name": fake.name(),
        "origin": route["origin"],
        "destination": route["destination"],
        "shipment_status": random.choice(
            ["Created", "Dispatched", "In Transit"]
        ),
        "dispatch_time": dispatch_time.isoformat(),

        # Simulation metadata only.
        "temperature_scenario": scenario,

        "readings": []
    }

    for reading_number, temperature in enumerate(temperatures):

        humidity = round(
            random.uniform(
                config.MIN_HUMIDITY,
                config.MAX_HUMIDITY
            ),
            2
        )

        latitude, longitude = generate_gps_coordinates(
            route,
            reading_number
        )

        recorded_at = dispatch_time + timedelta(
            minutes=(
                config.READING_INTERVAL_MINUTES * reading_number
            )
        )

        shipment["readings"].append({
            "temperature_c": temperature,
            "humidity_percent": humidity,
            "latitude": latitude,
            "longitude": longitude,
            "recorded_at": recorded_at.isoformat()
        })

    return shipment


def generate_all_shipments():
    """Generate all configured shipments."""

    return [
        generate_shipment(i)
        for i in range(1, config.NUM_SHIPMENTS + 1)
    ]


def main():
    """Generate shipment data and save it as JSON."""

    random.seed(config.RANDOM_SEED)
    Faker.seed(config.RANDOM_SEED)

    shipments = generate_all_shipments()

    output_file = Path(__file__).with_name(
        "generated_shipments.json"
    )

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(shipments, file, indent=4)

    total_readings = sum(
        len(s["readings"]) for s in shipments
    )

    upper_breaches = 0
    lower_breaches = 0

    scenario_summary = {}

    for shipment in shipments:

        medicine = next(
            m for m in config.MEDICINES
            if m["medicine_code"] == shipment["medicine_code"]
        )

        scenario = shipment["temperature_scenario"]

        scenario_summary[scenario] = (
            scenario_summary.get(scenario, 0) + 1
        )

        for reading in shipment["readings"]:

            temperature = reading["temperature_c"]

            if temperature > medicine["max_temperature"]:
                upper_breaches += 1

            elif temperature < medicine["min_temperature"]:
                lower_breaches += 1

    print("\nShipment generation completed successfully!")
    print("Total shipments:", len(shipments))
    print("Total readings:", total_readings)
    print("Upper breaches:", upper_breaches)
    print("Lower breaches:", lower_breaches)

    print("\nScenario distribution:")

    for scenario, count in scenario_summary.items():
        print(f"{scenario}: {count}")

    print("\nOutput saved to:", output_file)


if __name__ == "__main__":
    main()
