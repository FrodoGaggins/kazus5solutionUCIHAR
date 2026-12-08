import re
from app.repositories.user_repository import email_exists, username_exists

USERNAME_PATTERN = re.compile(r"^[a-zA-Z0-9_-]{3,32}$")
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

def validate_registration_data(data: dict) -> list[str]:
    errors = []
    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    password_confirm = data.get("password_confirm")

    if not username or not USERNAME_PATTERN.match(username): errors.append("Невалидно потребителско име (3-32 символа).")
    elif username_exists(username): errors.append("Потребителското име е заето.")

    if not email or len(email) > 120 or not EMAIL_PATTERN.match(email): errors.append("Невалиден имейл адрес.")
    elif email_exists(email): errors.append("Имейлът вече е регистриран.")

    if len(password) < 8: errors.append("Паролата трябва да е поне 8 символа.")
    if password_confirm is not None and password != password_confirm: errors.append("Паролите не съвпадат.")
    return errors
