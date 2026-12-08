import os
from datetime import timedelta
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

def resolve_database_url(default_sqlite_path: Path) -> str:
    direct_url = os.environ.get("DATABASE_URL")
    if direct_url:
        if direct_url.startswith("postgres://"):
            return direct_url.replace("postgres://", "postgresql+psycopg2://", 1)
        return direct_url
    host = os.environ.get("DB_HOST", "localhost")
    port = os.environ.get("DB_PORT", "5432")
    name = os.environ.get("DB_NAME", "gait_db")
    user = os.environ.get("DB_USER")
    password = os.environ.get("DB_PASSWORD")
    if user and password:
        return f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{name}"
    if user:
        return f"postgresql+psycopg2://{user}@{host}:{port}/{name}"
    return f"sqlite:///{default_sqlite_path}"

class BaseConfig:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO").upper()
    WTF_CSRF_ENABLED = True
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_UPLOAD_MB", "5")) * 1024 * 1024
    UPLOAD_FOLDER = os.environ.get("UPLOAD_FOLDER", str(BASE_DIR / "var" / "uploads"))
    GAIT_ARTIFACT_DIR = os.environ.get("GAIT_ARTIFACT_DIR", str(BASE_DIR / "ml" / "artifacts"))

class DevelopmentConfig(BaseConfig):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = resolve_database_url(BASE_DIR / "gait_dev.db")
    SESSION_COOKIE_SECURE = False

class ProductionConfig(BaseConfig):
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = resolve_database_url(BASE_DIR / "gait_prod.db")
    SESSION_COOKIE_SECURE = True

class TestingConfig(BaseConfig):
    TESTING = True
    DEBUG = False
    WTF_CSRF_ENABLED = False
    SESSION_COOKIE_SECURE = False
    SQLALCHEMY_DATABASE_URI = os.environ.get("TEST_DATABASE_URL", "sqlite:///:memory:")

CONFIG_BY_NAME = {"development": DevelopmentConfig, "production": ProductionConfig, "testing": TestingConfig}

def get_config(env_name: str | None = None):
    name = (env_name or os.environ.get("FLASK_ENV") or "development").lower()
    return CONFIG_BY_NAME.get(name, DevelopmentConfig)
