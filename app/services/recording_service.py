import json, os, uuid
from pathlib import Path
from app.extensions import db
from app.repositories.recording_repository import create_recording, delete_recording, find_recording_by_id, list_recordings_for_user
from app.validators.sensor_validator import validate_sensor_window

def save_live_recording_metadata(user_id: int, payload: dict, upload_dir: str):
    errors = validate_sensor_window(payload)
    if errors: return False, errors, None
    fname = f"u{user_id}_{uuid.uuid4().hex}.json"
    (Path(upload_dir) / fname).write_text(json.dumps(payload), encoding="utf-8")
    rec = create_recording(user_id, fname)
    db.session.commit()
    return True, [], rec

def get_user_recording_or_status(recording_id: int, user_id: int):
    rec = find_recording_by_id(recording_id)
    if not rec: return "not_found", None
    if rec.user_id != user_id: return "forbidden", None
    return "ok", rec

def list_recordings_by_owner(user_id: int): return list_recordings_for_user(user_id)

def remove_recording(recording_id: int, user_id: int, upload_dir: str):
    status, rec = get_user_recording_or_status(recording_id, user_id)
    if status != "ok": return status, ["Нямате достъп."]
    fp = Path(upload_dir) / rec.filename
    if fp.exists(): fp.unlink(missing_ok=True)
    delete_recording(rec)
    db.session.commit()
    return "ok", []
