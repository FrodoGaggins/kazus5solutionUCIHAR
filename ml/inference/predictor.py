from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import keras

from config.settings import CHANNELS, SAMPLING_RATE_HZ, WINDOW_SAMPLES
from preprocessing.features import extract_features


class GaitPredictor:
    """Load saved Keras artifacts and predict identities from raw sensor windows."""

    def __init__(self, model, preprocessing: dict):
        self.model = model
        self.preprocessing = preprocessing
        self.channels = tuple(preprocessing["channels"])
        self.window_samples = int(preprocessing["window_samples"])
        self.sampling_rate = float(preprocessing["sampling_rate_hz"])
        self.scaler_mean = np.asarray(
            preprocessing["scaler_mean"], dtype=np.float32
        )
        self.scaler_scale = np.asarray(
            preprocessing["scaler_scale"], dtype=np.float32
        )
        self.class_ids = [int(value) for value in preprocessing["class_ids"]]
        self.unknown_threshold = float(preprocessing["unknown_threshold"])

    @classmethod
    def from_artifacts(cls, artifact_directory: str | Path):
        artifact_directory = Path(artifact_directory)
        model_path = artifact_directory / "gait_identification.keras"
        preprocessing_path = artifact_directory / "preprocessing.json"
        if not model_path.exists() or not preprocessing_path.exists():
            raise FileNotFoundError(
                "Expected gait_identification.keras and preprocessing.json "
                f"inside {artifact_directory}"
            )
        model = keras.models.load_model(model_path)
        with preprocessing_path.open("r", encoding="utf-8") as file:
            preprocessing = json.load(file)
        return cls(model, preprocessing)

    def predict_window(self, raw_window: np.ndarray) -> dict:
        raw_window = np.asarray(raw_window, dtype=np.float32)
        expected_shape = (self.window_samples, len(self.channels))
        if raw_window.shape != expected_shape:
            raise ValueError(
                f"Expected raw window shape {expected_shape}, got {raw_window.shape}"
            )
        if not np.isfinite(raw_window).all():
            raise ValueError("Raw sensor window contains NaN or infinite values")

        features = extract_features(
            raw_window,
            sampling_rate=self.sampling_rate,
        )[0]
        scaled_features = (
            (features - self.scaler_mean) / self.scaler_scale
        ).astype(np.float32)[None, :]
        probabilities = self.model.predict(scaled_features, verbose=0)[0]
        class_index = int(np.argmax(probabilities))
        confidence = float(probabilities[class_index])
        is_unknown = confidence < self.unknown_threshold
        return {
            "predicted_person": (
                None if is_unknown else self.class_ids[class_index]
            ),
            "confidence": confidence,
            "is_unknown": bool(is_unknown),
            "scores": probabilities.astype(float).tolist(),
        }

    def predict_windows(self, raw_windows: np.ndarray) -> list[dict]:
        raw_windows = np.asarray(raw_windows, dtype=np.float32)
        if raw_windows.ndim != 3:
            raise ValueError("raw_windows must have shape (n, 128, 6)")
        return [self.predict_window(window) for window in raw_windows]

    def predict_csv(self, csv_path: str | Path) -> list[dict]:
        """Predict non-overlapping 128-sample windows from a six-column CSV."""
        frame = pd.read_csv(csv_path)
        missing = [channel for channel in self.channels if channel not in frame.columns]
        if missing:
            raise ValueError(f"CSV is missing required columns: {missing}")

        numeric = frame.loc[:, self.channels].apply(
            pd.to_numeric, errors="coerce"
        )
        if numeric.isna().any().any():
            raise ValueError("CSV sensor columns contain missing or non-numeric values")

        values = numeric.to_numpy(dtype=np.float32)
        if len(values) < self.window_samples:
            raise ValueError(
                f"CSV needs at least {self.window_samples} rows; got {len(values)}"
            )

        windows = [
            values[start:start + self.window_samples]
            for start in range(0, len(values) - self.window_samples + 1,
                               self.window_samples)
        ]
        return self.predict_windows(np.asarray(windows, dtype=np.float32))
