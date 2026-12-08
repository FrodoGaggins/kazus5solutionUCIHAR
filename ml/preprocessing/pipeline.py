"""Public preprocessing entry points used by training and inference."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from config.settings import ACTIVITY_IDS, CHANNELS, CLASS_IDS
from preprocessing.features import FEATURE_NAMES, extract_features
from preprocessing.scaler import FeatureScaler
from preprocessing.split import chronological_group_split


def prepare_dataset(windows, activities, subjects, original_order=None):
    """Filter activities, extract features, split chronologically, fit train scaler.

    Returns a dictionary containing arrays, split indices, split feature matrices,
    labels encoded as 0..29, the fitted scaler, and split summary.
    """
    windows = np.asarray(windows, dtype=np.float32)
    activities = np.asarray(activities, dtype=np.int64)
    subjects = np.asarray(subjects, dtype=np.int64)
    if original_order is None:
        original_order = np.arange(len(windows), dtype=np.int64)
    original_order = np.asarray(original_order, dtype=np.int64)

    if not (len(windows) == len(activities) == len(subjects) == len(original_order)):
        raise ValueError("Windows and metadata arrays must have equal lengths")

    keep = np.isin(activities, ACTIVITY_IDS)
    windows = windows[keep]
    activities = activities[keep]
    subjects = subjects[keep]
    original_order = original_order[keep]

    features = extract_features(windows)
    train_idx, validation_idx, test_idx, split_summary = (
        chronological_group_split(subjects, activities, original_order)
    )

    scaler = FeatureScaler().fit(features[train_idx])
    scaled_features = scaler.transform(features)

    class_to_index = {person_id: index for index, person_id in enumerate(CLASS_IDS)}
    try:
        labels = np.asarray(
            [class_to_index[int(person_id)] for person_id in subjects],
            dtype=np.int64,
        )
    except KeyError as error:
        raise ValueError(f"Unexpected subject ID: {error.args[0]}") from error

    return {
        "windows": windows,
        "activities": activities,
        "subjects": subjects,
        "original_order": original_order,
        "features": features,
        "scaled_features": scaled_features,
        "labels": labels,
        "train_indices": train_idx,
        "validation_indices": validation_idx,
        "test_indices": test_idx,
        "x_train": scaled_features[train_idx],
        "y_train": labels[train_idx],
        "x_validation": scaled_features[validation_idx],
        "y_validation": labels[validation_idx],
        "x_test": scaled_features[test_idx],
        "y_test": labels[test_idx],
        "scaler": scaler,
        "split_summary": split_summary,
    }


def build_preprocessing_metadata(scaler, unknown_threshold, selected_architecture):
    """Create the exact preprocessing metadata needed to reproduce inference."""
    return {
        "schema_version": 1,
        "channels": list(CHANNELS),
        "sampling_rate_hz": 50.0,
        "window_samples": 128,
        "window_seconds": 2.56,
        "feature_names": list(FEATURE_NAMES),
        "feature_extraction": (
            "For each of 6 sensor channels and acceleration/gyroscope magnitude: "
            "mean, standard deviation, min, max, RMS, dominant non-DC FFT "
            "frequency in Hz, normalized spectral entropy."
        ),
        "scaler_mean": scaler.mean_.tolist(),
        "scaler_scale": scaler.scale_.tolist(),
        "class_ids": list(CLASS_IDS),
        "class_to_index": {str(person_id): index for index, person_id in enumerate(CLASS_IDS)},
        "index_to_class": {str(index): person_id for index, person_id in enumerate(CLASS_IDS)},
        "activity_names": {
            "1": "walking",
            "2": "walking_upstairs",
            "3": "walking_downstairs",
        },
        "unknown_threshold": float(unknown_threshold),
        "selected_architecture": selected_architecture,
        "model_input_dim": len(FEATURE_NAMES),
        "class_output_dim": len(CLASS_IDS),
        "sensor_assumptions": {
            "acceleration_unit": "g including gravity",
            "gyroscope_unit": "rad/s",
            "phone_placement": "waist/hip",
            "sampling_rate_hz": 50.0,
        },
        "test_examples": [],
    }


def save_preprocessing_metadata(metadata, output_path):
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as file:
        json.dump(metadata, file, ensure_ascii=False, indent=2)
