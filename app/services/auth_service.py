from flask_login import login_user, logout_user
from werkzeug.security import check_password_hash, generate_password_hash
from app.extensions import db
from app.repositories.user_repository import create_user, find_user_by_email, find_user_by_username
from app.schemas.registration_schema import parse_login_payload, parse_registration_payload
from app.validators.login_validator import validate_login_data
from app.validators.registration_validator import validate_registration_data

def register_user_account(raw_data: dict, auto_login: bool = True):
    cleaned = parse_registration_payload(raw_data)
    errors = validate_registration_data(cleaned)
    if errors: return False, errors, None
    user = create_user(cleaned["username"], cleaned["email"], generate_password_hash(cleaned["password"]))
    db.session.commit()
    if auto_login: login_user(user)
    return True, [], user

def authenticate_user_account(raw_data: dict):
    cleaned = parse_login_payload(raw_data)
    errors = validate_login_data(cleaned)
    if errors: return False, errors, None
    ident = cleaned["identifier"]
    user = find_user_by_email(ident.lower()) if "@" in ident else find_user_by_username(ident)
    if user is None or not check_password_hash(user.password_hash, cleaned["password"]):
        return False, ["Невалидни данни за вход."], None
    login_user(user)
    return True, [], user

def logout_user_account() -> None: logout_user()
