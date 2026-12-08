# Gait Identification

An integrated Flask web app for gait-based identification. The browser records motion or parses a CSV; Flask validates and resamples the raw samples, then the Python ML package extracts features, scales them, runs the model, applies the unknown threshold, and stores the result. The browser contains no model inference or ML preprocessing.

## Setup

Use a Python version supported by the TensorFlow wheel available for your platform. The included training run was verified with Python 3.14 and TensorFlow 2.22.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Edit `.env`: set a private random `SECRET_KEY` and your hosted PostgreSQL provider's connection URL. Include the provider's SSL option, commonly `?sslmode=require`. `.env` is ignored by Git. If `DATABASE_URL` is unset, development uses a local SQLite database instead.

Train the model if the two required files are absent from `ml/artifacts/`. The command downloads the UCI HAR dataset automatically, trains and compares the three existing MLP architectures, evaluates the selected model, and saves the results:

```bash
cd ml && python -m scripts.train && cd ..
```

Create the database tables and start Flask from the `final/` directory:

```bash
flask --app run.py init-db
python run.py
```

Open http://127.0.0.1:5000, create an account, and go to Identify. `init-db` creates the initial schema for a fresh database. This project has no committed migration history yet; add and review migrations before applying future schema changes. For production, set `FLASK_ENV=production`, use a strong `SECRET_KEY`, and run `gunicorn "run:app" --bind 0.0.0.0:8000` behind HTTPS.

## Sensor input

The model expects about 2.56 seconds of motion: 128 samples at 50 Hz, with the phone held at the waist/hip. Its channel order is `total_acc_x`, `total_acc_y`, `total_acc_z` in g including gravity, then `body_gyro_x`, `body_gyro_y`, `body_gyro_z` in rad/s. Browser sensor readings are converted to those units. CSV values must already use them and have those six headers plus `timestamp` or `time_s`; the app validates the sample count, numeric values, duration, and approximate sampling rate.

On the Identify page, **Try sample** runs an included test window through the server model. It is a read-only parity check: it displays the model's saved reference output and does not create a recording or history entry. It does not show the ground-truth identity or measure accuracy on a new user's gait. Use a phone recording or CSV for an actual prediction.

Each live/CSV prediction is stored with its sensor window and belongs to the signed-in user. The dashboard links to recent and full prediction history. Inference is available through authenticated `POST /api/predictions/infer`; the reference check is `GET /api/predictions/example`.

## Architecture

- `app/`: Flask pages, authentication, database persistence, validation, history, and inference endpoints.
- `static/` and `app/templates/`: the integrated frontend. JavaScript handles capture, CSV parsing, and result display only.
- `ml/`: the retained Python training and inference package. `GaitPredictor` owns feature extraction, train-fitted scaling, Keras inference, and unknown-person rejection.

## Model And Results

The trained model and its matching preprocessing parameters are in `ml/artifacts/gait_identification.keras` and `ml/artifacts/preprocessing.json`. The same folder contains `evaluation_metrics.json`, architecture comparison results, confusion matrix, per-person/per-activity reports, and split details. The current run selected architecture B. On the prescribed chronological held-out split it achieved 90.03% test accuracy, 89.58% macro-F1, and 93.51% majority-vote accuracy; the naive majority baseline was 4.04%.

These metrics use the assignment's chronological per-person/per-activity split after combining the original UCI train and test partitions. They are not results from the original subject-independent UCI split and do not establish performance on new people, phones, placements, or walking conditions. The model is a prototype, not an authentication or access-control system.

Generated model artifacts and downloaded dataset files are ignored by Git. Include the trained `ml/artifacts/` directory when deploying, or train on the target environment. Run tests with `python -m pytest -q tests` from `final/` and `python -m pytest -q tests` from `final/ml/`.