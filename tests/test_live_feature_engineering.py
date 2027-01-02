
import unittest
from datetime import datetime, timedelta, timezone

from ml.live_feature_engineering import (
    create_live_features,
    MODEL_FEATURES,
)


class TestLiveFeatureEngineering(unittest.TestCase):

    def setUp(self):
        """Create 12 sample historical readings."""

        self.readings = []

        start_time = datetime(
            2027, 1, 2, 10, 0,
            tzinfo=timezone.utc
        )

        for i in range(12):

            self.readings.append({
                "temperature_c": 4.0 + (i * 0.1),
                "humidity_percent": 50.0 + i,
                "latitude": 13.0827,
                "longitude": 80.2707,
                "min_temperature_c": 2.0,
                "max_temperature_c": 8.0,
                "recorded_at": (
                    start_time + timedelta(minutes=5 * i)
                )
            })

    def test_feature_count(self):

        features = create_live_features(self.readings)

        self.assertEqual(features.shape, (1, 36))

    def test_feature_order(self):

        features = create_live_features(self.readings)

        self.assertEqual(
            list(features.columns),
            MODEL_FEATURES
        )

    def test_latest_temperature(self):

        features = create_live_features(self.readings)

        self.assertAlmostEqual(
            features.iloc[0]["temperature_c"],
            5.1
        )

    def test_temperature_lag_1(self):

        features = create_live_features(self.readings)

        self.assertAlmostEqual(
            features.iloc[0]["temperature_lag_1"],
            5.0
        )

    def test_temperature_lag_3(self):

        features = create_live_features(self.readings)

        self.assertAlmostEqual(
            features.iloc[0]["temperature_lag_3"],
            4.8
        )

    def test_temperature_lag_6(self):

        features = create_live_features(self.readings)

        self.assertAlmostEqual(
            features.iloc[0]["temperature_lag_6"],
            4.5
        )

    def test_missing_history_handling(self):

        features = create_live_features(
            self.readings[:1]
        )

        self.assertEqual(
            features.iloc[0]["has_history_1"],
            0
        )

        self.assertEqual(
            features.iloc[0]["has_history_3"],
            0
        )

        self.assertEqual(
            features.iloc[0]["has_history_6"],
            0
        )

    def test_empty_readings(self):

        with self.assertRaises(ValueError):
            create_live_features([])

    def test_missing_required_column(self):

        invalid_readings = [
            {
                "temperature_c": 4.0,
                "recorded_at": datetime.now(timezone.utc)
            }
        ]

        with self.assertRaises(ValueError):
            create_live_features(invalid_readings)


if __name__ == "__main__":
    unittest.main()
