
import unittest

import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parent.parent / "ingestion")
)

from clean_readings import clean_readings


class TestCleanReadings(unittest.TestCase):

    def setUp(self):
        self.reading = {
            "raw_reading_id": 1,
            "shipment_id": 1,
            "sensor_id": 1,
            "temperature_c": 4.5,
            "humidity_percent": 55,
            "latitude": 13.0827,
            "longitude": 80.2707,
            "recorded_at": "2026-12-11T10:00:00"
        }

    def test_valid_reading(self):
        cleaned, rejected = clean_readings([self.reading.copy()])

        self.assertEqual(len(cleaned), 1)
        self.assertEqual(len(rejected), 0)

    def test_missing_temperature(self):
        reading = self.reading.copy()
        reading["temperature_c"] = None

        cleaned, rejected = clean_readings([reading])

        self.assertEqual(len(cleaned), 0)
        self.assertEqual(len(rejected), 1)

    def test_duplicate_reading(self):
        reading1 = self.reading.copy()
        reading2 = self.reading.copy()

        cleaned, rejected = clean_readings([reading1, reading2])

        self.assertEqual(len(cleaned), 1)
        self.assertEqual(len(rejected), 1)

    def test_invalid_humidity(self):
        reading = self.reading.copy()
        reading["humidity_percent"] = 150

        cleaned, rejected = clean_readings([reading])

        self.assertEqual(len(cleaned), 0)
        self.assertEqual(len(rejected), 1)

    def test_invalid_latitude(self):
        reading = self.reading.copy()
        reading["latitude"] = 100

        cleaned, rejected = clean_readings([reading])

        self.assertEqual(len(cleaned), 0)
        self.assertEqual(len(rejected), 1)

    def test_invalid_longitude(self):
        reading = self.reading.copy()
        reading["longitude"] = 200

        cleaned, rejected = clean_readings([reading])

        self.assertEqual(len(cleaned), 0)
        self.assertEqual(len(rejected), 1)

    def test_invalid_timestamp(self):
        reading = self.reading.copy()
        reading["recorded_at"] = "invalid-date"

        cleaned, rejected = clean_readings([reading])

        self.assertEqual(len(cleaned), 0)
        self.assertEqual(len(rejected), 1)


if __name__ == "__main__":
    unittest.main()
