
import unittest

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(PROJECT_ROOT / "ingestion"))
sys.path.insert(0, str(PROJECT_ROOT / "data-generator"))

from validate_data import validate_reading


class TestDataValidation(unittest.TestCase):

    def setUp(self):
        # A normal sample sensor reading
        self.reading = {
            "shipment_code": "SHP001",
            "medicine_code": "MED001",
            "vehicle_code": "VEH001",
            "temperature_c": 5.0,
            "humidity_percent": 50.0,
            "latitude": 13.0827,
            "longitude": 80.2707,
            "recorded_at": "2026-12-10T10:00:00+00:00"
        }

    def test_normal_reading(self):
        is_valid, errors, reading = validate_reading(
            self.reading.copy()
        )

        self.assertTrue(is_valid)
        self.assertEqual(errors, [])
        self.assertEqual(reading["temperature_status"], "NORMAL")

    def test_temperature_breach(self):
        self.reading["temperature_c"] = 12.0

        is_valid, errors, reading = validate_reading(
            self.reading.copy()
        )

        self.assertTrue(is_valid)
        self.assertEqual(reading["temperature_status"], "BREACH")

    def test_invalid_humidity(self):
        self.reading["humidity_percent"] = 150.0

        is_valid, errors, reading = validate_reading(
            self.reading.copy()
        )

        self.assertFalse(is_valid)
        self.assertIn(
            "Humidity must be between 0 and 100",
            errors
        )

    def test_missing_temperature(self):
        del self.reading["temperature_c"]

        is_valid, errors, reading = validate_reading(
            self.reading.copy()
        )

        self.assertFalse(is_valid)
        self.assertIn("Missing field: temperature_c", errors)

    def test_invalid_latitude(self):
        self.reading["latitude"] = 100.0

        is_valid, errors, reading = validate_reading(
            self.reading.copy()
        )

        self.assertFalse(is_valid)
        self.assertIn("Invalid latitude", errors)

    def test_invalid_longitude(self):
        self.reading["longitude"] = 200.0

        is_valid, errors, reading = validate_reading(
            self.reading.copy()
        )

        self.assertFalse(is_valid)
        self.assertIn("Invalid longitude", errors)

    def test_unknown_medicine(self):
        self.reading["medicine_code"] = "MED999"

        is_valid, errors, reading = validate_reading(
            self.reading.copy()
        )

        self.assertFalse(is_valid)
        self.assertIn("Unknown medicine code", errors)

    def test_invalid_timestamp(self):
        self.reading["recorded_at"] = "invalid-date"

        is_valid, errors, reading = validate_reading(
            self.reading.copy()
        )

        self.assertFalse(is_valid)
        self.assertIn("Invalid timestamp format", errors)


if __name__ == "__main__":
    unittest.main()
