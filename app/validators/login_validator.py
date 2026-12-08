def validate_login_data(data: dict) -> list[str]:
    errors = []
    identifier = (data.get("identifier") or data.get("email") or data.get("username") or "").strip()
    password = data.get("password") or ""
    if not identifier or len(identifier) > 120: errors.append("Невалиден идентификатор.")
    if not password or len(password) > 256: errors.append("Въведете парола.")
    return errors
