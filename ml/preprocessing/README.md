# Preprocessing module

The preprocessing implementation is split by responsibility:

- `features.py`: raw `(128, 6)` sensor window → 56 numeric features.
- `split.py`: chronological per-person/per-activity 70/15/15 split.
- `scaler.py`: train-fitted standardization.
- `pipeline.py`: public orchestration function `prepare_dataset(...)` and creation of `preprocessing.json` metadata.

All feature extraction is deterministic and can be called from Python inference code. No visualization is included.
