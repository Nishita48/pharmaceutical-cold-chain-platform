
import unittest
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

from ml.prepare_future_features import create_features
from ml.live_feature_engineering import (
    create_live_features,
    MODEL_FEATURES,
)


class TestLiveFeatureParity(unittest.TestCase):

    def test_live_features_match_training_features(self):

        start_time = datetime(
            2027, 1, 2, 10, 0,
            tzinfo=timezone.utc
        )

        readings = []

        for i in range(12):
            readings.append({
                "shipment_code": "SHP001",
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

        # Generate features using the original training pipeline.
        training_df = pd.DataFrame(readings)

        training_features = create_features(training_df)

        expected = training_features.iloc[-1][
            MODEL_FEATURES
        ].to_numpy(dtype=float)

        # Generate features using the live pipeline.
        live_features = create_live_features(readings)

        actual = live_features.iloc[0].to_numpy(dtype=float)

        # Compare every feature value.
        np.testing.assert_allclose(
            actual,
            expected,
            rtol=1e-10,
            atol=1e-10
        )


if __name__ == "__main__":
    unittest.main()
