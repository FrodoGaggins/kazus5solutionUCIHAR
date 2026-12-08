from __future__ import annotations

import numpy as np


class FeatureScaler:
    """Small serializable standard scaler fitted on training features only."""

    def __init__(self):
        self.mean_ = None
        self.scale_ = None

    def fit(self, features: np.ndarray):
        features = np.asarray(features, dtype=np.float32)
        if features.ndim != 2 or len(features) == 0:
            raise ValueError("features must be a non-empty 2D array")
        self.mean_ = features.mean(axis=0).astype(np.float32)
        scale = features.std(axis=0).astype(np.float32)
        self.scale_ = np.where(scale == 0.0, 1.0, scale).astype(np.float32)
        return self

    def transform(self, features: np.ndarray) -> np.ndarray:
        if self.mean_ is None or self.scale_ is None:
            raise RuntimeError("Scaler must be fitted before transform")
        features = np.asarray(features, dtype=np.float32)
        if features.shape[-1] != len(self.mean_):
            raise ValueError("Feature dimension does not match fitted scaler")
        return ((features - self.mean_) / self.scale_).astype(np.float32)

    def fit_transform(self, features: np.ndarray) -> np.ndarray:
        return self.fit(features).transform(features)
