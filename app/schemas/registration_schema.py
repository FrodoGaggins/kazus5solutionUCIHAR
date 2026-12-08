def parse_registration_payload(raw: dict) -> dict:
    return {"username": (raw.get("username") or "").strip(), "email": (raw.get("email") or "").strip().lower(), "password": raw.get("password") or "", "password_confirm": raw.get("password_confirm")}

def parse_login_payload(raw: dict) -> dict:
    return {"identifier": (raw.get("identifier") or raw.get("email") or raw.get("username") or "").strip(), "password": raw.get("password") or ""}
