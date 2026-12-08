from __future__ import annotations

import json
from pathlib import Path

import keras
import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix

from config.settings import (
    ACTIVITY_IDS,
    ARTIFACT_DIRECTORY,
    CLASS_IDS,
    SEED,
)
from data.uci_har import load_uci_har
from evaluation.metrics import evaluate_classifier, naive_majority_baseline
from preprocessing.features import FEATURE_NAMES
from preprocessing.pipeline import prepare_dataset, build_preprocessing_metadata, save_preprocessing_metadata
from training.trainer import calibrate_unknown_threshold, train_and_compare


def _json_default(value):
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return float(value)
    if isinstance(value, np.ndarray):
        return value.tolist()
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def main():
    keras.utils.set_random_seed(SEED)
    ARTIFACT_DIRECTORY.mkdir(parents=True, exist_ok=True)

    print("Loading UCI HAR raw inertial signals...")
    windows, activities, subjects, original_order = load_uci_har()
    prepared = prepare_dataset(windows, activities, subjects, original_order)
    windows = prepared["windows"]
    activities = prepared["activities"]
    subjects = prepared["subjects"]
    original_order = prepared["original_order"]
    train_idx = prepared["train_indices"]
    validation_idx = prepared["validation_indices"]
    test_idx = prepared["test_indices"]
    x_train, y_train = prepared["x_train"], prepared["y_train"]
    x_validation, y_validation = prepared["x_validation"], prepared["y_validation"]
    x_test, y_test = prepared["x_test"], prepared["y_test"]
    scaler = prepared["scaler"]
    split_summary = prepared["split_summary"]

    print("Training and comparing architectures A, B and C...")
    trained_models, histories, experiment_rows, selected_architecture = (
        train_and_compare(
            x_train,
            y_train,
            x_validation,
            y_validation,
        )
    )
    selected_model = trained_models[selected_architecture]
    unknown_threshold = calibrate_unknown_threshold(
        selected_model,
        x_validation,
        y_validation,
    )

    print(f"Selected architecture: {selected_architecture}")
    print(f"Validation-calibrated unknown threshold: {unknown_threshold:.4f}")
    print("Evaluating held-out test split...")
    test_subjects = subjects[test_idx]
    test_activities = activities[test_idx]
    test_order = original_order[test_idx]
    evaluation = evaluate_classifier(
        selected_model,
        x_test,
        y_test,
        test_subjects,
        test_activities,
        test_order,
    )
    baseline_accuracy = naive_majority_baseline(y_train, y_test)

    model_path = ARTIFACT_DIRECTORY / "gait_identification.keras"
    selected_model.save(model_path)

    preprocessing = build_preprocessing_metadata(
        scaler, unknown_threshold, selected_architecture
    )

    # Include three deterministic raw windows and expected model probabilities
    # so a consuming application can perform a parity/smoke test.
    test_probabilities = selected_model.predict(x_test[:3], verbose=0)
    for index in range(min(3, len(test_idx))):
        preprocessing["test_examples"].append({
            "raw_window": windows[test_idx[index]].tolist(),
            "expected_probabilities": test_probabilities[index].tolist(),
            "expected_person_id": int(
                CLASS_IDS[int(np.argmax(test_probabilities[index]))]
            ),
        })

    save_preprocessing_metadata(
        preprocessing, ARTIFACT_DIRECTORY / "preprocessing.json"
    )

    metrics = {
        "selected_architecture": selected_architecture,
        "test_accuracy": evaluation["test_accuracy"],
        "test_macro_f1": evaluation["test_macro_f1"],
        "majority_vote_accuracy": evaluation["majority_vote_accuracy"],
        "naive_baseline_accuracy": baseline_accuracy,
        "unknown_threshold": unknown_threshold,
        "validation_architecture_comparison": experiment_rows,
        "split_sizes": {
            "train": int(len(train_idx)),
            "validation": int(len(validation_idx)),
            "test": int(len(test_idx)),
        },
    }
    with (ARTIFACT_DIRECTORY / "evaluation_metrics.json").open(
        "w", encoding="utf-8"
    ) as file:
        json.dump(metrics, file, ensure_ascii=False, indent=2, default=_json_default)

    pd.DataFrame(experiment_rows).to_csv(
        ARTIFACT_DIRECTORY / "experiment_results.csv", index=False
    )
    pd.DataFrame(
        evaluation["confusion_matrix"],
        index=CLASS_IDS,
        columns=CLASS_IDS,
    ).to_csv(ARTIFACT_DIRECTORY / "confusion_matrix.csv")
    pd.DataFrame(evaluation["per_person"]).to_csv(
        ARTIFACT_DIRECTORY / "per_person_metrics.csv", index=False
    )
    pd.DataFrame(evaluation["per_activity"]).to_csv(
        ARTIFACT_DIRECTORY / "per_activity_metrics.csv", index=False
    )
    pd.DataFrame(evaluation["majority_vote_rows"]).to_csv(
        ARTIFACT_DIRECTORY / "majority_vote_results.csv", index=False
    )
    with (ARTIFACT_DIRECTORY / "classification_report.json").open(
        "w", encoding="utf-8"
    ) as file:
        json.dump(
            evaluation["classification_report"],
            file,
            ensure_ascii=False,
            indent=2,
            default=_json_default,
        )
    pd.DataFrame(split_summary).to_csv(
        ARTIFACT_DIRECTORY / "split_summary.csv", index=False
    )

    # Reload and compare predictions to verify the saved Keras model.
    reloaded_model = keras.models.load_model(model_path)
    reloaded_probabilities = reloaded_model.predict(x_test[:3], verbose=0)
    original_probabilities = selected_model.predict(x_test[:3], verbose=0)
    if not np.allclose(
        original_probabilities, reloaded_probabilities, rtol=1e-5, atol=1e-6
    ):
        raise RuntimeError("Saved/reloaded model predictions do not match")

    print("\nTraining and evaluation complete.")
    print(f"Test accuracy: {evaluation['test_accuracy']:.4f}")
    print(f"Test macro-F1: {evaluation['test_macro_f1']:.4f}")
    print(f"Majority-vote accuracy: {evaluation['majority_vote_accuracy']:.4f}")
    print(f"Naive baseline accuracy: {baseline_accuracy:.4f}")
    print(f"Artifacts saved to: {ARTIFACT_DIRECTORY.resolve()}")


if __name__ == "__main__":
    main()
