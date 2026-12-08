from __future__ import annotations

import numpy as np

from config.settings import CHANNELS, SAMPLING_RATE_HZ, WINDOW_SAMPLES

FEATURES_PER_SIGNAL = (
    "mean",
    "std",
    "min",
    "max",
    "rms",
    "dominant_frequency_hz",
    "spectral_entropy",
)

FEATURE_NAMES = tuple(
    f"{channel}_{feature}"
    for channel in CHANNELS
    for feature in FEATURES_PER_SIGNAL
) + tuple(
    f"{group}_{feature}"
    for group in ("acc_magnitude", "gyro_magnitude")
    for feature in FEATURES_PER_SIGNAL
)


def _signal_features(signal: np.ndarray, sampling_rate: float) -> list[float]:
    signal = np.asarray(signal, dtype=np.float32)
    centered = signal - float(np.mean(signal))
    power = np.abs(np.fft.rfft(centered)) ** 2
    frequencies = np.fft.rfftfreq(len(signal), d=1.0 / sampling_rate)

    if len(power) > 1 and float(np.sum(power[1:])) > 0.0:
        non_dc_power = power[1:]
        non_dc_frequencies = frequencies[1:]
        dominant_frequency = float(
            non_dc_frequencies[int(np.argmax(non_dc_power))]
        )
        probabilities = non_dc_power / np.sum(non_dc_power)
        entropy = float(
            -np.sum(probabilities * np.log(probabilities + 1e-12))
        )
        entropy /= float(np.log(max(len(probabilities), 2)))
    else:
        dominant_frequency = 0.0
        entropy = 0.0

    return [
        float(np.mean(signal)),
        float(np.std(signal)),
        float(np.min(signal)),
        float(np.max(signal)),
        float(np.sqrt(np.mean(np.square(signal)))),
        dominant_frequency,
        entropy,
    ]


def extract_window_features(
    window: np.ndarray,
    sampling_rate: float = SAMPLING_RATE_HZ,
) -> np.ndarray:
    """Extract the 56 deterministic features from one (128, 6) window."""
    window = np.asarray(window, dtype=np.float32)
    expected_shape = (WINDOW_SAMPLES, len(CHANNELS))
    if window.shape != expected_shape:
        raise ValueError(
            f"Expected one window with shape {expected_shape}, got {window.shape}"
        )
    if not np.isfinite(window).all():
        raise ValueError("Sensor window contains NaN or infinite values")

    features = []
    for channel_index in range(len(CHANNELS)):
        features.extend(
            _signal_features(window[:, channel_index], sampling_rate)
        )

    acceleration_magnitude = np.linalg.norm(window[:, :3], axis=1)
    gyroscope_magnitude = np.linalg.norm(window[:, 3:], axis=1)
    features.extend(_signal_features(acceleration_magnitude, sampling_rate))
    features.extend(_signal_features(gyroscope_magnitude, sampling_rate))

    result = np.asarray(features, dtype=np.float32)
    if result.shape != (len(FEATURE_NAMES),):
        raise RuntimeError("Feature extraction produced an unexpected dimension")
    return result


def extract_features(
    windows: np.ndarray,
    sampling_rate: float = SAMPLING_RATE_HZ,
) -> np.ndarray:
    """Extract features from one window or a batch of windows."""
    windows = np.asarray(windows, dtype=np.float32)
    if windows.ndim == 2:
        windows = windows[None, ...]
    expected_shape = (WINDOW_SAMPLES, len(CHANNELS))
    if windows.ndim != 3 or windows.shape[1:] != expected_shape:
        raise ValueError(
            f"Expected (n, {expected_shape[0]}, {expected_shape[1]}), "
            f"got {windows.shape}"
        )
    if len(windows) == 0:
        return np.empty((0, len(FEATURE_NAMES)), dtype=np.float32)

    return np.stack(
        [extract_window_features(window, sampling_rate) for window in windows],
        axis=0,
    ).astype(np.float32)
