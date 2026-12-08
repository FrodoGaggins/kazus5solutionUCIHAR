from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)


def evaluate_classifier(
    model,
    x_test: np.ndarray,
    y_test: np.ndarray,
    subjects: np.ndarray,
    activities: np.ndarray,
    original_order: np.ndarray,
):
    """Return test metrics, per-person/activity metrics, and majority-vote result."""
    probabilities = model.predict(x_test, verbose=0)
    predictions = np.argmax(probabilities, axis=1)
    labels = np.arange(30)

    confusion = confusion_matrix(y_test, predictions, labels=labels)
    report = classification_report(
        y_test,
        predictions,
        labels=labels,
        target_names=[f"person_{person_id}" for person_id in range(1, 31)],
        output_dict=True,
        zero_division=0,
    )

    per_person = []
    for class_index in np.unique(y_test):
        mask = y_test == class_index
        per_person.append({
            "person_id": int(class_index + 1),
            "accuracy": float(accuracy_score(y_test[mask], predictions[mask])),
            "windows": int(mask.sum()),
        })

    per_activity = []
    for activity_id in (1, 2, 3):
        mask = activities == activity_id
        if mask.any():
            per_activity.append({
                "activity_id": int(activity_id),
                "accuracy": float(accuracy_score(y_test[mask], predictions[mask])),
                "windows": int(mask.sum()),
            })

    metadata = pd.DataFrame({
        "subject": subjects,
        "activity": activities,
        "original_order": original_order,
        "y_true": y_test,
        "y_pred": predictions,
    })
    voting_rows = []
    for (subject_id, activity_id), frame in metadata.sort_values(
        "original_order", kind="stable"
    ).groupby(["subject", "activity"], sort=False):
        predicted = frame["y_pred"].to_numpy(dtype=np.int64)
        true_label = int(frame["y_true"].iloc[0])
        for start in range(0, len(predicted), 5):
            chunk = predicted[start:start + 5]
            if len(chunk) == 0:
                continue
            voted_class = int(np.bincount(chunk, minlength=30).argmax())
            voting_rows.append({
                "subject": int(subject_id),
                "activity": int(activity_id),
                "windows": int(len(chunk)),
                "true_person_id": true_label + 1,
                "voted_person_id": voted_class + 1,
            })

    voting_accuracy = (
        float(np.mean([
            row["true_person_id"] == row["voted_person_id"]
            for row in voting_rows
        ]))
        if voting_rows else 0.0
    )

    return {
        "test_accuracy": float(accuracy_score(y_test, predictions)),
        "test_macro_f1": float(f1_score(
            y_test, predictions, average="macro", labels=labels, zero_division=0
        )),
        "majority_vote_accuracy": voting_accuracy,
        "confusion_matrix": confusion.tolist(),
        "per_person": per_person,
        "per_activity": per_activity,
        "classification_report": report,
        "predictions": predictions,
        "probabilities": probabilities,
        "majority_vote_rows": voting_rows,
    }


def naive_majority_baseline(y_train: np.ndarray, y_test: np.ndarray) -> float:
    """Accuracy of always predicting the most frequent training person."""
    most_common_class = int(np.bincount(y_train, minlength=30).argmax())
    return float(np.mean(y_test == most_common_class))
