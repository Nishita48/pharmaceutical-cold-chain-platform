
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import psycopg

sys.path.insert(
    0,
    str(Path(__file__).resolve().parent.parent / "database")
)

from insert_data import insert_shipments, insert_raw_readings


class TestDatabaseInsertion(unittest.TestCase):

    def get_mock_cursor(self, mock_connection):
        return (
            mock_connection.return_value
            .__enter__.return_value.cursor.return_value
            .__enter__.return_value
        )

    @patch("insert_data.get_connection")
    def test_invalid_medicine_reference(self, mock_connection):
        shipment = {
            "shipment_code": "TEST001",
            "medicine_code": "MED999",
            "vehicle_code": "VEH001"
        }

        cursor = self.get_mock_cursor(mock_connection)
        cursor.fetchone.return_value = None

        with self.assertRaisesRegex(ValueError, "Medicine not found"):
            insert_shipments([shipment])

    @patch("insert_data.get_connection")
    def test_invalid_vehicle_reference(self, mock_connection):
        shipment = {
            "shipment_code": "TEST002",
            "medicine_code": "MED001",
            "vehicle_code": "VEH999"
        }

        cursor = self.get_mock_cursor(mock_connection)
        cursor.fetchone.side_effect = [None, (1,), None]

        with self.assertRaisesRegex(ValueError, "Vehicle not found"):
            insert_shipments([shipment])

    @patch("insert_data.get_connection")
    def test_successful_shipment_insertion(self, mock_connection):
        shipment = {
            "shipment_code": "TEST003",
            "medicine_code": "MED001",
            "vehicle_code": "VEH001",
            "origin": "Chennai",
            "destination": "Bengaluru",
            "dispatch_time": "2026-12-11T10:00:00",
            "shipment_status": "In Transit"
        }

        cursor = self.get_mock_cursor(mock_connection)
        cursor.fetchone.side_effect = [
            None, (1,), (1,), (101,)
        ]

        result = insert_shipments([shipment])

        self.assertEqual(result, {"TEST003": 101})

    @patch("insert_data.get_connection")
    def test_duplicate_shipment_is_skipped(self, mock_connection):
        shipment = {
            "shipment_code": "SHP001",
            "medicine_code": "MED001",
            "vehicle_code": "VEH001"
        }

        cursor = self.get_mock_cursor(mock_connection)
        cursor.fetchone.return_value = (1,)

        result = insert_shipments([shipment])

        self.assertEqual(result, {"SHP001": 1})
        cursor.execute.assert_called_once()

    @patch("insert_data.get_connection")
    def test_successful_raw_reading_insertion(self, mock_connection):
        shipments = [{
            "shipment_code": "TEST004",
            "readings": [{
                "temperature_c": 4.5,
                "humidity_percent": 55,
                "latitude": 13.0827,
                "longitude": 80.2707,
                "recorded_at": "2026-12-11T10:00:00"
            }]
        }]

        cursor = self.get_mock_cursor(mock_connection)

        # First execution retrieves shipment ID.
        cursor.fetchone.return_value = (101,)

        # Second execution inserts the raw reading.
        cursor.rowcount = 1

        insert_raw_readings(shipments)

        self.assertEqual(cursor.execute.call_count, 2)
        self.assertEqual(cursor.rowcount, 1)

    @patch("insert_data.get_connection")
    def test_duplicate_raw_reading_is_skipped(self, mock_connection):
        shipments = [{
            "shipment_code": "TEST004",
            "readings": [{
                "temperature_c": 4.5,
                "humidity_percent": 55,
                "latitude": 13.0827,
                "longitude": 80.2707,
                "recorded_at": "2026-12-11T10:00:00"
            }]
        }]

        cursor = self.get_mock_cursor(mock_connection)

        cursor.fetchone.return_value = (101,)

        # ON CONFLICT DO NOTHING results in zero inserted rows.
        cursor.rowcount = 0

        insert_raw_readings(shipments)

        self.assertEqual(cursor.execute.call_count, 2)
        self.assertEqual(cursor.rowcount, 0)

    @patch("insert_data.get_connection")
    def test_missing_shipment_reference(self, mock_connection):
        shipments = [{
            "shipment_code": "UNKNOWN",
            "readings": []
        }]

        cursor = self.get_mock_cursor(mock_connection)
        cursor.fetchone.return_value = None

        with self.assertRaisesRegex(ValueError, "Shipment not found"):
            insert_raw_readings(shipments)

    @patch("insert_data.get_connection")
    def test_raw_reading_sql_error(self, mock_connection):
        shipments = [{
            "shipment_code": "TEST005",
            "readings": [{
                "temperature_c": 4.5,
                "humidity_percent": 55,
                "latitude": 13.0827,
                "longitude": 70.2707,
                "recorded_at": "2026-12-11T10:00:00"
            }]
        }]

        cursor = self.get_mock_cursor(mock_connection)
        cursor.fetchone.return_value = (101,)

        # Shipment lookup succeeds; raw insertion raises an error.
        cursor.execute.side_effect = [
            None,
            psycopg.errors.CheckViolation(
                "Test SQL constraint error"
            )
        ]

        with self.assertRaises(psycopg.Error):
            insert_raw_readings(shipments)


if __name__ == "__main__":
    unittest.main()
