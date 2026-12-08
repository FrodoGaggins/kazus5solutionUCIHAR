from __future__ import annotations

import time

import numpy as np
import keras
from sklearn.metrics import accuracy_score, f1_score

from config.settings import SEED
from models.architectures import MODEL_BUILDERS


def train_and_compare(
    x_train: np.ndarray,
    y_train: np.ndarray,
    x_validation: np.ndarray,
    y_validation: np.ndarray,
    epochs: int = 100,
    batch_size: int = 128,
    patience: int = 10,
):
    """Train A/B/C under comparable conditions and rank by validation macro-F1."""
    keras.utils.set_random_seed(SEED)
    input_dim = int(x_train.shape[1])
    trained = {}
    histories = {}
    rows = []

    expectations = {
        "A": "A compact shallow/wide baseline should learn useful nonlinear boundaries.",
        "B": "Batch normalization and dropout may improve generalization and stability.",
        "C": "Residual connections may help optimization in a deeper feature MLP.",
    }

    for architecture_name, builder in MODEL_BUILDERS.items():
        keras.backend.clear_session()
        keras.utils.set_random_seed(SEED)
        model = builder(input_dim=input_dim)
        callbacks = [
            keras.callbacks.EarlyStopping(
                monitor="val_loss",
                patience=patience,
                restore_best_weights=True,
            ),
            keras.callbacks.ReduceLROnPlateau(
                monitor="val_loss",
                factor=0.5,
                patience=max(2, patience // 2),
                min_lr=1e-5,
            ),
        ]

        start_time = time.perf_counter()
        history = model.fit(
            x_train,
            y_train,
            validation_data=(x_validation, y_validation),
            epochs=epochs,
            batch_size=batch_size,
            callbacks=callbacks,
            verbose=2,
        )
        training_seconds = time.perf_counter() - start_time

        validation_probabilities = model.predict(x_validation, verbose=0)
        validation_predictions = np.argmax(validation_probabilities, axis=1)
        validation_accuracy = accuracy_score(
            y_validation, validation_predictions
        )
        validation_macro_f1 = f1_score(
            y_validation,
            validation_predictions,
            average="macro",
            labels=np.arange(30),
            zero_division=0,
        )

        start_prediction = time.perf_counter()
        model.predict(x_validation[:1], verbose=0)
        prediction_start = time.perf_counter()
        for _ in range(20):
            model.predict(x_validation[:1], verbose=0)
        prediction_latency_ms = (
            (time.perf_counter() - prediction_start) / 20 * 1000
        )

        model_size_bytes = _estimate_keras_size(model)
        rows.append({
            "architecture": architecture_name,
            "expectation_before_training": expectations[architecture_name],
            "validation_accuracy": float(validation_accuracy),
            "validation_macro_f1": float(validation_macro_f1),
            "parameters": int(model.count_params()),
            "keras_file_size_kb": float(model_size_bytes / 1024),
            "training_seconds": float(training_seconds),
            "prediction_latency_ms": float(prediction_latency_ms),
            "epochs_trained": len(history.history["loss"]),
        })
        trained[architecture_name] = model
        histories[architecture_name] = history

    rows.sort(key=lambda row: row["validation_macro_f1"], reverse=True)
    selected_name = rows[0]["architecture"]
    return trained, histories, rows, selected_name


def _estimate_keras_size(model) -> int:
    """Estimate .keras size by saving a temporary model archive."""
    import os
    import tempfile

    with tempfile.TemporaryDirectory() as temporary_directory:
        path = os.path.join(temporary_directory, "temporary.keras")
        model.save(path)
        return os.path.getsize(path)


def calibrate_unknown_threshold(
    model,
    x_validation: np.ndarray,
    y_validation: np.ndarray,
    quantile: float = 0.05,
) -> float:
    """Use the requested quantile of confidence on correctly classified val rows."""
    probabilities = model.predict(x_validation, verbose=0)
    predictions = np.argmax(probabilities, axis=1)
    confidences = np.max(probabilities, axis=1)
    correct_confidences = confidences[predictions == y_validation]
    if len(correct_confidences) == 0:
        return 0.50
    return float(np.quantile(correct_confidences, quantile))
