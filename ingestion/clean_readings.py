
from datetime import datetime


REQUIRED_FIELDS = [
    "raw_reading_id",
    "shipment_id",
    "temperature_c",
    "recorded_at"
]


def clean_readings(raw_readings):
    cleaned_readings = []
    rejected_readings = []
    seen_ids = set()

    for reading in raw_readings:
        errors = []

        # Check required fields
        for field in REQUIRED_FIELDS:
            if reading.get(field) is None:
                errors.append(f"Missing field: {field}")

        if errors:
            rejected_readings.append({
                "reading": reading,
                "errors": errors
            })
            continue

        # Prevent duplicate readings
        raw_id = reading["raw_reading_id"]

        if raw_id in seen_ids:
            rejected_readings.append({
                "reading": reading,
                "errors": ["Duplicate raw reading ID"]
            })
            continue

        seen_ids.add(raw_id)

        # Validate numeric values
        try:
            temperature = float(reading["temperature_c"])

            if not -100 <= temperature <= 100:
                raise ValueError("Temperature outside accepted sensor range")

            humidity = reading.get("humidity_percent")

            if humidity is not None:
                humidity = float(humidity)

                if not 0 <= humidity <= 100:
                    raise ValueError("Invalid humidity")

            latitude = reading.get("latitude")
            longitude = reading.get("longitude")

            if latitude is not None:
                latitude = float(latitude)
                if not -90 <= latitude <= 90:
                    raise ValueError("Invalid latitude")

            if longitude is not None:
                longitude = float(longitude)
                if not -180 <= longitude <= 180:
                    raise ValueError("Invalid longitude")

            # Validate timestamp
            timestamp = reading["recorded_at"]

            if isinstance(timestamp, str):
                timestamp = datetime.fromisoformat(
                    timestamp.replace("Z", "+00:00")
                )

        except (ValueError, TypeError) as error:
            rejected_readings.append({
                "reading": reading,
                "errors": [str(error)]
            })
            continue

        # Prepare cleaned record
        cleaned_record = {
            "raw_reading_id": raw_id,
            "shipment_id": reading["shipment_id"],
            "sensor_id": reading.get("sensor_id"),
            "temperature_c": temperature,
            "humidity_percent": humidity,
            "latitude": latitude,
            "longitude": longitude,
            "recorded_at": timestamp
        }

        cleaned_readings.append(cleaned_record)

    return cleaned_readings, rejected_readings


if __name__ == "__main__":
    sample_readings = [
        {
            "raw_reading_id": 1,
            "shipment_id": 1,
            "sensor_id": 1,
            "temperature_c": 4.5,
            "humidity_percent": 55,
            "latitude": 13.0827,
            "longitude": 80.2707,
            "recorded_at": "2026-12-11T10:00:00"
        },
        {
            "raw_reading_id": 2,
            "shipment_id": 1,
            "sensor_id": 2,
            "temperature_c": 4.5,
            "humidity_percent": 55,
            "latitude": 13.0827,
            "longitude": 80.2707,
            "recorded_at": "2026-12-11T10:05:00"
        }
    ]
    
    cleaned, rejected = clean_readings(sample_readings)

    print("\nDATA CLEANING SUMMARY")
    print("---------------------")
    print(f"Input readings: {len(sample_readings)}")
    print(f"Cleaned readings: {len(cleaned)}")
    print(f"Rejected readings: {len(rejected)}")

    if cleaned:
        print("\nSample cleaned record:")
        print(cleaned[0])

    if rejected:
        print("\nRejected records:")
        for item in rejected:
            print(item)