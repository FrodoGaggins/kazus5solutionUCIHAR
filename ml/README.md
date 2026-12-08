# Gait Identification — ML Package

This package is the server-side ML component of the integrated Flask application in the parent directory. It owns training, feature extraction, scaling, Keras inference, and unknown-person rejection. Flask loads its `GaitPredictor`; frontend code does not execute ML logic.

## What it does

- Downloads and loads the UCI HAR raw inertial signals (six channels, 128 samples per window).
- Keeps activity IDs 1, 2, and 3.
- Creates a chronological 70/15/15 split within each `(person, activity)` group.
- Extracts the same 56 engineered features used by the companion notebook.
- Fits feature scaling on training data only.
- Builds and compares three distinct Keras MLP architectures.
- Selects the best architecture using **validation macro-F1**.
- Calibrates an unknown-person confidence threshold from correctly classified validation windows.
- Evaluates once on the held-out test split.
- Saves the selected model and preprocessing metadata.
- Exposes a Python inference service for raw `(128, 6)` windows and CSV recordings. The web app uses it after browser capture or CSV parsing.

## Directory structure

```text
ml/
├── config/
│   ├── __init__.py
│   └── settings.py
├── data/
│   ├── __init__.py
│   └── uci_har.py
├── preprocessing/
│   ├── __init__.py
│   ├── features.py
│   ├── split.py
│   └── scaler.py
├── models/
│   ├── __init__.py
│   ├── architectures.py
│   └── model.py
├── training/
│   ├── __init__.py
│   └── trainer.py
├── evaluation/
│   ├── __init__.py
│   └── metrics.py
├── inference/
│   ├── __init__.py
│   └── predictor.py
├── scripts/
│   ├── train.py
│   └── predict_csv.py
├── tests/
│   ├── test_features.py
│   └── test_split.py
└── requirements.txt
```

## Environment

The integrated training run was verified with Python 3.14 and TensorFlow 2.22. Use a Python version supported by the TensorFlow wheel available for your platform. From the parent `final/` directory, install the combined requirements once:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Preprocessing And Model

**Preprocessing:** `preprocessing/pipeline.py` orchestrates filtering, feature extraction, chronological splitting, train-only scaling, and `preprocessing.json` metadata. Its public entry point is `prepare_dataset(...)`. The detailed operations are in `features.py`, `split.py`, and `scaler.py`.

**Model:** `models/architectures.py` contains the three Keras architectures. `models/model.py` exposes `build_model("A")`, `build_model("B")`, or `build_model("C")`. All have 30 softmax outputs and use `sparse_categorical_crossentropy`.

## Train And Evaluate

Run from this directory (`final/ml/`):

```bash
python -m scripts.train
```

The UCI HAR archive is downloaded automatically if it is not already present. The script writes:

```text
artifacts/
├── gait_identification.keras
├── preprocessing.json
├── evaluation_metrics.json
├── experiment_results.csv
├── confusion_matrix.csv
├── per_person_metrics.csv
├── per_activity_metrics.csv
├── majority_vote_results.csv
├── classification_report.json
└── split_summary.csv
```

The first run downloads UCI HAR automatically. Training compares A/B/C, selects by validation macro-F1, calibrates the unknown threshold from validation predictions, evaluates the held-out test split, and verifies that the saved Keras model reloads with equivalent predictions. The current run selected B (validation macro-F1 90.56%). Test accuracy was 90.03%, test macro-F1 89.58%, majority-vote accuracy 93.51%, and the naive majority baseline 4.04%.

The three architecture fits took about 54 seconds total on the machine used for these artifacts; wall-clock time also includes data loading and evaluation. These metrics follow the assignment protocol: combine original UCI train/test data, then split chronologically within each person/activity group. This is not the original subject-independent UCI evaluation and does not establish accuracy on unseen people or devices. The script does not create plots or diagrams; those remain notebook deliverables.

## Python Inference

The Flask application loads the predictor from `artifacts/`. A Python caller can use the same service directly:

```python
from inference.predictor import GaitPredictor

predictor = GaitPredictor.from_artifacts("artifacts")

result = predictor.predict_window(raw_window)
print(result)
```

The raw channel order must be:

1. `total_acc_x`
2. `total_acc_y`
3. `total_acc_z`
4. `body_gyro_x`
5. `body_gyro_y`
6. `body_gyro_z`

Units and acquisition assumptions must match the UCI HAR data: acceleration in g including gravity, gyroscope in rad/s, 50 Hz, phone at the waist/hip. Device axes and phone placement can differ in real recordings; the application must not assume that unit conversion alone makes differently oriented sensor data equivalent.

For a CSV with the six exact channel headers:

```python
results = predictor.predict_csv("recording.csv")
```

CSV inference splits a longer recording into non-overlapping 128-row windows. It rejects missing/non-numeric sensor values rather than silently filling them.

## Output contract

`predict_window` returns a Python dictionary:

```python
{
    "predicted_person": 12,  # None when rejected as unknown
    "confidence": 0.94,
    "is_unknown": False,
    "scores": [0.01, ...]    # 30 probabilities, in person-ID order 1..30
}
```

The class scores are ordered by `class_ids` in `preprocessing.json`.

## Tests

```bash
python -m pytest -q tests
```

The tests cover deterministic feature dimensionality and split integrity. The training script also reloads the saved Keras model and checks prediction parity before it exits. Integrated Flask tests are in the parent `tests/` directory. Generated `artifacts/` and downloaded UCI data are excluded from Git by the parent `.gitignore`.

## Important methodological note

The assignment notebook combines the official UCI `train` and `test` partitions and then applies the required chronological split by person/activity. This package follows that same procedure so that the package and notebook use a consistent experiment. The resulting split is therefore the assignment's prescribed split, not the original UCI subject-independent train/test split.
