from app.extensions import db
from app.repositories.recording_repository import list_recordings_for_user
from app.repositories.user_repository import email_exists, find_user_by_id, update_user, username_exists

def get_user_profile(user_id: int): return find_user_by_id(user_id)
def get_user_recordings(user_id: int): return list_recordings_for_user(user_id)

def update_user_profile(user_id: int, username: str | None = None, email: str | None = None):
    user = find_user_by_id(user_id)
    if not user: return False, ["Потребителят не е намерен."], None
    new_u = username.strip() if username else user.username
    new_e = email.strip().lower() if email else user.email
    if new_u != user.username and username_exists(new_u): return False, ["Заето име."], None
    if new_e != user.email and email_exists(new_e): return False, ["Зает имейл."], None
    update_user(user, username=new_u, email=new_e)
    db.session.commit()
    return True, [], user
