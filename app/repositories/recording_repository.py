from app.extensions import db
from app.models.recording import Recording

def create_recording(user_id: int, filename: str) -> Recording:
    rec = Recording(user_id=user_id, filename=filename)
    db.session.add(rec)
    return rec

def find_recording_by_id(recording_id: int) -> Recording | None: return db.session.get(Recording, recording_id)
def list_recordings_for_user(user_id: int) -> list[Recording]: return Recording.query.filter_by(user_id=user_id).order_by(Recording.created_at.desc()).all()
def is_recording_owned_by_user(recording_id: int, user_id: int) -> bool:
    rec = db.session.get(Recording, recording_id)
    return rec is not None and rec.user_id == user_id
def delete_recording(recording: Recording) -> None: db.session.delete(recording)
