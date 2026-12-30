
import random
import json

from datetime import datetime, timedelta, timezone
from pathlib import Path

from faker import Faker

import config


# ==========================================
# INITIALIZATION
# ==========================================

fake = Faker("en_IN")


# ==========================================
# GPS GENERATION
# ==========================================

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


# ==========================================
# TEMPERATURE GENERATION
# ==========================================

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
    Generate a continuous temperature time series.

    Scenarios:
    1. Normal
    2. Gradual warming
    3. Gradual cooling
    4. Sudden excursion
    """

    readings = []

    minimum = medicine["min_temperature"]
    maximum = medicine["max_temperature"]

    # Start within the permitted range
    temperature = random.uniform(
        minimum + 0.5,
        maximum - 0.5
    )

    # Select when the temperature trend begins
    trend_start = random.randint(30, 150)

    # Select warming or cooling direction for sudden excursion
    sudden_direction = random.choice(["warming", "cooling"])

    # Select when the sudden excursion begins
    sudden_start = random.randint(40, 230)

    # Duration of sudden excursion
    sudden_duration = random.randint(4, 12)

    for reading_number in range(config.READINGS_PER_SHIPMENT):

        # Small random environmental fluctuation
        noise = random.uniform(-0.12, 0.12)

        if scenario == "normal":

            # Mean-reverting temperature movement
            midpoint = (minimum + maximum) / 2

            temperature += (
                (midpoint - temperature) * 0.08
                + noise
            )

            # Keep normal scenario inside permitted limits
            temperature = max(
                minimum + 0.2,
                min(maximum - 0.2, temperature)
            )

        elif scenario == "gradual_warming":

            if reading_number >= trend_start:

                temperature += random.uniform(0.025, 0.055)

            else:

                temperature += noise

        elif scenario == "gradual_cooling":

            if reading_number >= trend_start:

                temperature -= random.uniform(0.025, 0.055)

            else:

                temperature += noise

        elif scenario == "sudden_excursion":

            if (
                sudden_start
                <= reading_number
                < sudden_start + sudden_duration
            ):

                if sudden_direction == "warming":

                    temperature += random.uniform(0.5, 1.0)

                else:

                    temperature -= random.uniform(0.5, 1.0)

            elif reading_number >= sudden_start + sudden_duration:

                # Gradually return toward permitted range
                midpoint = (minimum + maximum) / 2

                temperature += (
                    (midpoint - temperature) * 0.15
                    + noise
                )

            else:

                temperature += noise

        temperature = max(
            config.BREACH_MIN_TEMPERATURE,
            min(config.BREACH_MAX_TEMPERATURE, temperature)
        )

        readings.append(round(temperature, 2))

    return readings


# ==========================================
# SHIPMENT GENERATION
# ==========================================

def generate_shipment(shipment_number):
    """Generate shipment details and sensor readings."""

    medicine = random.choice(config.MEDICINES)

    route = random.choice(config.ROUTES)

    shipment_code = f"SHP{shipment_number:03d}"

    vehicle_code = f"VEH{random.randint(1, 3):03d}"

    dispatch_time = datetime.now(timezone.utc)

    # Select one scenario for the entire shipment
    scenario = select_temperature_scenario()

    # Generate continuous temperature readings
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

        # Simulation metadata.
        # Do not use this as an ML input feature.
        "temperature_scenario": scenario,

        "readings": []
    }

    # Generate sensor readings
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
                config.READING_INTERVAL_MINUTES
                * reading_number
            )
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


# ==========================================
# GENERATE ALL SHIPMENTS
# ==========================================

def generate_all_shipments():
    """Generate all configured shipments."""

    shipments = []

    for i in range(1, config.NUM_SHIPMENTS + 1):

        shipment = generate_shipment(i)

        shipments.append(shipment)

    return shipments


# ==========================================
# MAIN FUNCTION
# ==========================================

def main():
    """Generate shipment data and save it as JSON."""

    random.seed(config.RANDOM_SEED)

    Faker.seed(config.RANDOM_SEED)

    shipments = generate_all_shipments()

    output_file = Path(__file__).with_name(
        "generated_shipments.json"
    )

    with open(output_file, "w", encoding="utf-8") as file:

        json.dump(
            shipments,
            file,
            indent=4
        )

    total_readings = sum(
        len(shipment["readings"])
        for shipment in shipments
    )

    total_upper_breaches = 0

    total_lower_breaches = 0

    scenario_summary = {}

    for shipment in shipments:

        medicine = next(
            item
            for item in config.MEDICINES
            if item["medicine_code"] == shipment["medicine_code"]
        )

        scenario = shipment["temperature_scenario"]

        scenario_summary[scenario] = (
            scenario_summary.get(scenario, 0) + 1
        )

        for reading in shipment["readings"]:

            temperature = reading["temperature_c"]

            if temperature > medicine["max_temperature"]:

                total_upper_breaches += 1

            elif temperature < medicine["min_temperature"]:

                total_lower_breaches += 1

    print("\nShipment generation completed successfully!")

    print(f"Total shipments: {len(shipments)}")

    print(f"Total sensor readings: {total_readings}")

    print(f"Upper temperature breaches: {total_upper_breaches}")

    print(f"Lower temperature breaches: {total_lower_breaches}")

    print("\nScenario distribution:")

    for scenario, count in scenario_summary.items():

        print(f"{scenario}: {count}")

    print(f"\nOutput saved to: {output_file}")

    if shipments:

        print("\nSample shipment metadata:")

        print(
            json.dumps(
                {
                    "shipment_code": shipments[0]["shipment_code"],
                    "carrier_name": shipments[0]["carrier_name"],
                    "driver_name": shipments[0]["driver_name"],
                    "temperature_scenario": shipments[0][
                        "temperature_scenario"
                    ]
                },
                indent=4
            )
        )


if __name__ == "__main__":

    main()
