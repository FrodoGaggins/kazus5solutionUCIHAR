from datetime import datetime, timezone
from app.extensions import db

def utc_now(): return datetime.now(timezone.utc)

class Prediction(db.Model):
    __tablename__ = "predictions"
    id = db.Column(db.Integer, primary_key=True)
    recording_id = db.Column(db.Integer, db.ForeignKey("recordings.id", ondelete="CASCADE"), nullable=False, index=True)
    predicted_person = db.Column(db.Integer, nullable=True)
    confidence = db.Column(db.Float, nullable=False)
    is_unknown = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)
    recording = db.relationship("Recording", back_populates="predictions")
