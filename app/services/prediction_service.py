import numpy as np

from app.extensions import db
from app.repositories.prediction_repository import create_prediction, delete_prediction, find_prediction_by_id
from app.repositories.recording_repository import is_recording_owned_by_user
from app.schemas.prediction_schema import validate_prediction_payload
from app.services.recording_service import save_live_recording_metadata
from app.validators.sensor_validator import validate_sensor_window


def infer_live_recording(user_id: int, payload: dict, predictor, upload_dir: str):
    errors = validate_sensor_window(payload)
    if errors:
        return "bad_request", errors, None, None

    channels = (
        "total_acc_x",
        "total_acc_y",
        "total_acc_z",
        "body_gyro_x",
        "body_gyro_y",
        "body_gyro_z",
    )
    samples = payload["samples"]
    timestamps = np.asarray([sample["timestamp"] for sample in samples], dtype=np.float64)
    if timestamps[-1] - timestamps[0] > 20.0:
        timestamps /= 1000.0
    timestamps -= timestamps[0]
    target_times = np.linspace(0.0, timestamps[-1], 128, dtype=np.float64)
    values = np.asarray(
        [[sample[channel] for channel in channels] for sample in samples],
        dtype=np.float32,
    )
    window = np.column_stack(
        [np.interp(target_times, timestamps, values[:, index]) for index in range(len(channels))]
    ).astype(np.float32)
    result = predictor.predict_window(window)

    saved, errors, recording = save_live_recording_metadata(
        user_id, payload, upload_dir
    )
    if not saved:
        return "bad_request", errors, None, None

    status, errors, prediction = record_prediction_result(
        user_id,
        {
            "recording_id": recording.id,
            "predicted_person": result["predicted_person"],
            "confidence": result["confidence"],
            "is_unknown": result["is_unknown"],
        },
    )
    return status, errors, prediction, result

def record_prediction_result(user_id: int, payload: dict):
    ok, errors, norm = validate_prediction_payload(payload)
    if not ok or norm is None: return "bad_request", errors, None
    if not is_recording_owned_by_user(norm["recording_id"], user_id):
        return "forbidden", ["Нямате права за този запис."], None
    pred = create_prediction(norm["recording_id"], norm["predicted_person"], norm["confidence"], norm["is_unknown"])
    db.session.commit()
    return "created", [], pred

def get_prediction_for_user(prediction_id: int, user_id: int):
    pred = find_prediction_by_id(prediction_id)
    if not pred: return "not_found", None
    if not pred.recording or pred.recording.user_id != user_id: return "forbidden", None
    return "ok", pred

def remove_prediction_for_user(prediction_id: int, user_id: int):
    status, pred = get_prediction_for_user(prediction_id, user_id)
    if status != "ok": return status, ["Нямате достъп."]
    delete_prediction(pred)
    db.session.commit()
    return "ok", []
