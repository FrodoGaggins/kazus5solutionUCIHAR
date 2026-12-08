from __future__ import annotations

import numpy as np

from config.settings import ACTIVITY_IDS


def chronological_group_split(
    subjects: np.ndarray,
    activities: np.ndarray,
    original_order: np.ndarray | None = None,
    train_fraction: float = 0.70,
    validation_fraction: float = 0.15,
):
    """Split each (subject, activity) group in chronological row order."""
    subjects = np.asarray(subjects, dtype=np.int64)
    activities = np.asarray(activities, dtype=np.int64)
    if not (len(subjects) == len(activities)):
        raise ValueError("subjects and activities must have equal lengths")
    if original_order is None:
        original_order = np.arange(len(subjects), dtype=np.int64)
    original_order = np.asarray(original_order, dtype=np.int64)
    if len(original_order) != len(subjects):
        raise ValueError("original_order has an incompatible length")
    if not 0 < train_fraction < 1:
        raise ValueError("train_fraction must be between 0 and 1")
    if not 0 < validation_fraction < 1:
        raise ValueError("validation_fraction must be between 0 and 1")
    if train_fraction + validation_fraction >= 1:
        raise ValueError("train + validation fractions must be below 1")

    train_indices, validation_indices, test_indices = [], [], []
    summary = []

    for subject_id in np.unique(subjects):
        for activity_id in ACTIVITY_IDS:
            group = np.flatnonzero(
                (subjects == subject_id) & (activities == activity_id)
            )
            group = group[np.argsort(original_order[group], kind="stable")]
            count = len(group)
            if count < 3:
                raise ValueError(
                    f"Group subject={subject_id}, activity={activity_id} "
                    f"has {count} windows; at least 3 are needed"
                )

            train_count = int(np.floor(count * train_fraction))
            validation_count = int(np.floor(count * validation_fraction))
            train_count = max(1, train_count)
            validation_count = max(1, validation_count)
            if train_count + validation_count >= count:
                train_count = count - 2
                validation_count = 1

            train_indices.extend(group[:train_count])
            validation_indices.extend(
                group[train_count:train_count + validation_count]
            )
            test_indices.extend(group[train_count + validation_count:])
            summary.append({
                "subject": int(subject_id),
                "activity": int(activity_id),
                "total": count,
                "train": train_count,
                "validation": validation_count,
                "test": count - train_count - validation_count,
            })

    return (
        np.asarray(sorted(train_indices), dtype=np.int64),
        np.asarray(sorted(validation_indices), dtype=np.int64),
        np.asarray(sorted(test_indices), dtype=np.int64),
        summary,
    )
