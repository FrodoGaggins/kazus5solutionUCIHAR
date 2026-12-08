from datetime import datetime, timezone
from app.extensions import db

def utc_now(): return datetime.now(timezone.utc)

class Recording(db.Model):
    __tablename__ = "recordings"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)
    user = db.relationship("User", back_populates="recordings")
    predictions = db.relationship("Prediction", back_populates="recording", cascade="all, delete-orphan", passive_deletes=True)
