from app.extensions import db
from app.models.user import User

def find_user_by_id(user_id: int) -> User | None: return db.session.get(User, user_id)
def find_user_by_email(email: str) -> User | None: return User.query.filter_by(email=email).first()
def find_user_by_username(username: str) -> User | None: return User.query.filter_by(username=username).first()
def email_exists(email: str) -> bool: return db.session.query(User.id).filter_by(email=email).first() is not None
def username_exists(username: str) -> bool: return db.session.query(User.id).filter_by(username=username).first() is not None

def create_user(username: str, email: str, password_hash: str) -> User:
    user = User(username=username, email=email, password_hash=password_hash)
    db.session.add(user)
    return user

def update_user(user: User, username: str | None = None, email: str | None = None, password_hash: str | None = None) -> User:
    if username is not None: user.username = username
    if email is not None: user.email = email
    if password_hash is not None: user.password_hash = password_hash
    return user

def delete_user(user: User) -> None: db.session.delete(user)
