
import json
import logging
from pathlib import Path

import joblib
import numpy as np

from ml.live_feature_engineering import (
    create_live_features,
    MODEL_FEATURES,
)


logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent

MODEL_FILE = (
    PROJECT_ROOT
    / "ml"
    / "models"
    / "future_breach_random_forest.joblib"
)

METADATA_FILE = (
    PROJECT_ROOT
    / "ml"
    / "models"
    / "future_breach_random_forest_metadata.json"
)


class LivePredictionService:
    """Generate future temperature-breach predictions."""

    def __init__(self):

        if not MODEL_FILE.exists():
            raise FileNotFoundError(
                f"Model file not found: {MODEL_FILE}"
            )

        if not METADATA_FILE.exists():
            raise FileNotFoundError(
                f"Model metadata not found: {METADATA_FILE}"
            )

        logger.info("Loading trained Random Forest model")

        self.model = joblib.load(MODEL_FILE)

        with open(
            METADATA_FILE,
            "r",
            encoding="utf-8"
        ) as file:
            self.metadata = json.load(file)

        self.threshold = float(
            self.metadata["prediction_threshold"]
        )

        self.prediction_horizon = int(
            self.metadata["prediction_horizon_minutes"]
        )

        expected_features = self.metadata["training_features"]

        if expected_features != MODEL_FEATURES:
            raise ValueError(
                "Model metadata feature order does not match "
                "live feature engineering."
            )

        if self.model.n_features_in_ != len(MODEL_FEATURES):
            raise ValueError(
                "Model feature count does not match "
                "live feature engineering."
            )

        if list(self.model.feature_names_in_) != MODEL_FEATURES:
            raise ValueError(
                "Saved model feature order does not match "
                "live feature engineering."
            )

        logger.info(
            "Model loaded successfully. Features: %d, Threshold: %.2f",
            len(MODEL_FEATURES),
            self.threshold
        )

    def predict(self, readings):
        """
        Predict whether the shipment will experience
        a temperature breach within the configured horizon.
        """

        if not readings:
            raise ValueError(
                "Cannot predict without historical readings."
            )

        features = create_live_features(readings)

        probabilities = self.model.predict_proba(features)

        classes = list(self.model.classes_)

        if 1 not in classes:
            raise ValueError(
                "Trained model does not contain the breach class."
            )

        breach_probability = float(
            probabilities[0][classes.index(1)]
        )

        prediction = (
            breach_probability >= self.threshold
        )

        result = {
            "prediction": int(prediction),
            "prediction_status": (
                "EARLY_WARNING" if prediction else "NORMAL"
            ),
            "breach_probability": breach_probability,
            "prediction_threshold": self.threshold,
            "prediction_horizon_minutes": self.prediction_horizon,
        }

        logger.info(
            "ML prediction completed. Probability: %.4f, Status: %s",
            breach_probability,
            result["prediction_status"]
        )

        return result


# Load the model once when the module is imported.
prediction_service = LivePredictionService()
