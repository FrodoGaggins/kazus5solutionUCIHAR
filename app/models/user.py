from datetime import datetime, timezone
from flask_login import UserMixin
from app.extensions import db, login_manager

def utc_now(): return datetime.now(timezone.utc)

class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)
    recordings = db.relationship("Recording", back_populates="user", cascade="all, delete-orphan", passive_deletes=True)

@login_manager.user_loader
def load_user(user_id: str):
    return db.session.get(User, int(user_id)) if user_id and user_id.isdigit() else None
