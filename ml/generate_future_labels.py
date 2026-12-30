
import json
import sys
from pathlib import Path
from datetime import datetime, timedelta

import pandas as pd

# Allow importing config from the data-generator folder.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "data-generator"))

import config


INPUT_FILE = (
    PROJECT_ROOT
    / "data-generator"
    / "generated_shipments.json"
)

OUTPUT_DIR = PROJECT_ROOT / "ml" / "datasets"

OUTPUT_FILE = OUTPUT_DIR / "future_breach_labels.csv"

PREDICTION_HORIZON_MINUTES = config.PREDICTION_HORIZON_MINUTES
READING_INTERVAL_MINUTES = config.READING_INTERVAL_MINUTES

FUTURE_READING_COUNT = (
    PREDICTION_HORIZON_MINUTES // READING_INTERVAL_MINUTES
)


def load_shipments():
    """Load generated shipment data from JSON."""

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Generated shipment file not found: {INPUT_FILE}"
        )

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        shipments = json.load(file)

    if not isinstance(shipments, list):
        raise ValueError("Expected shipment data to be a JSON list.")

    return shipments


def get_medicine_limits():
    """Create a medicine-code to temperature-limits mapping."""

    return {
        medicine["medicine_code"]: medicine
        for medicine in config.MEDICINES
    }


def is_temperature_breach(temperature, minimum, maximum):
    """Check whether a temperature violates permitted limits."""

    return temperature < minimum or temperature > maximum


def generate_future_labels(shipments):
    """
    Generate future temperature-breach labels.

    A reading receives label 1 if any of the next six readings
    breaches the medicine's permitted temperature range.

    The current reading is not included in its future window.
    """

    medicine_limits = get_medicine_limits()

    dataset = []

    for shipment in shipments:

        shipment_code = shipment["shipment_code"]
        medicine_code = shipment["medicine_code"]

        if medicine_code not in medicine_limits:
            raise ValueError(
                f"Unknown medicine code: {medicine_code}"
            )

        medicine = medicine_limits[medicine_code]

        minimum = medicine["min_temperature"]
        maximum = medicine["max_temperature"]

        scenario = shipment.get(
            "temperature_scenario",
            "unknown"
        )

        readings = sorted(
            shipment["readings"],
            key=lambda reading: datetime.fromisoformat(
                reading["recorded_at"]
            )
        )

        if len(readings) <= FUTURE_READING_COUNT:
            raise ValueError(
                f"Not enough readings for shipment {shipment_code}"
            )

        timestamps = [
            datetime.fromisoformat(reading["recorded_at"])
            for reading in readings
        ]

        # Verify that readings are exactly five minutes apart.
        expected_interval = timedelta(
            minutes=READING_INTERVAL_MINUTES
        )

        for i in range(1, len(timestamps)):
            if timestamps[i] - timestamps[i - 1] != expected_interval:
                raise ValueError(
                    f"Unexpected timestamp interval in "
                    f"{shipment_code} between readings "
                    f"{i - 1} and {i}."
                )

        # Exclude final six readings because their future
        # 30-minute observation window is incomplete.
        for i in range(
            len(readings) - FUTURE_READING_COUNT
        ):

            current_reading = readings[i]

            current_temperature = current_reading["temperature_c"]

            # Check only the next six readings.
            future_readings = readings[
                i + 1 : i + FUTURE_READING_COUNT + 1
            ]

            future_breach = any(
                is_temperature_breach(
                    reading["temperature_c"],
                    minimum,
                    maximum
                )
                for reading in future_readings
            )

            current_breach = is_temperature_breach(
                current_temperature,
                minimum,
                maximum
            )

            dataset.append({
                "shipment_code": shipment_code,
                "medicine_code": medicine_code,
                "medicine_name": medicine["medicine_name"],

                "temperature_c": current_temperature,
                "humidity_percent": current_reading[
                    "humidity_percent"
                ],

                "latitude": current_reading["latitude"],
                "longitude": current_reading["longitude"],

                "recorded_at": timestamps[i].isoformat(),

                "min_temperature_c": minimum,
                "max_temperature_c": maximum,

                "current_temperature_breach": int(
                    current_breach
                ),

                "future_temperature_breach": int(
                    future_breach
                ),

                # Simulation metadata only.
                # Never use this as a model input feature.
                "temperature_scenario": scenario
            })

    return dataset


def main():
    """Run the future temperature-breach labelling pipeline."""

    print("=" * 55)
    print("FUTURE TEMPERATURE-BREACH LABEL GENERATION")
    print("=" * 55)

    print(
        f"Prediction horizon: "
        f"{PREDICTION_HORIZON_MINUTES} minutes"
    )

    print(
        f"Future readings checked: "
        f"{FUTURE_READING_COUNT}"
    )

    shipments = load_shipments()

    print(f"\nShipments loaded: {len(shipments)}")

    dataset = generate_future_labels(shipments)

    df = pd.DataFrame(dataset)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    df.to_csv(OUTPUT_FILE, index=False)

    print("\nLABEL GENERATION COMPLETED")
    print("-" * 55)

    print(f"Total shipments: {len(shipments)}")
    print(f"Total labelled readings: {len(df)}")

    print("\nFuture breach distribution:")
    print(
        df["future_temperature_breach"]
        .value_counts()
        .sort_index()
        .rename(index={
            0: "No future breach",
            1: "Future breach"
        })
    )

    print("\nFuture breach percentages:")
    print(
        df["future_temperature_breach"]
        .value_counts(normalize=True)
        .sort_index()
        .mul(100)
        .round(2)
    )

    print("\nScenario distribution:")
    print(
        df.groupby("temperature_scenario")[
            "future_temperature_breach"
        ].agg(["count", "sum", "mean"])
    )

    print(f"\nOutput saved to: {OUTPUT_FILE}")

    print("\nSample labelled records:")
    print(df.head(5).to_string(index=False))


if __name__ == "__main__":
    main()
