import logging
import os
from pathlib import Path
from flask import Flask, jsonify, redirect, render_template, request, url_for
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.exceptions import HTTPException
from app.config import get_config
from app.extensions import csrf, db, login_manager, migrate
from app.routes import auth_bp, history_bp, main_bp, prediction_bp

def configure_logging(app: Flask) -> None:
    level = getattr(logging, app.config.get("LOG_LEVEL", "INFO"), logging.INFO)
    formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    if not app.logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(formatter)
        app.logger.addHandler(handler)
    app.logger.setLevel(level)
    logging.getLogger("werkzeug").setLevel(level)

def wants_json_response() -> bool:
    if request.path.startswith("/api/"):
        return True
    best = request.accept_mimetypes.best_match(["application/json", "text/html"])
    return best == "application/json" and request.accept_mimetypes["application/json"] > request.accept_mimetypes["text/html"]

def register_error_handlers(app: Flask) -> None:
    def handle_http(err: HTTPException):
        code = err.code or 500
        if wants_json_response():
            return jsonify({"error": err.name, "message": err.description}), code
        return render_template("error.html", code=code, title=err.name, message="Възникна грешка при заявката."), code

    def handle_db(err: SQLAlchemyError):
        app.logger.exception("DB Error: %s", err)
        db.session.rollback()
        if wants_json_response():
            return jsonify({"error": "DatabaseError", "message": "Грешка в базата данни."}), 500
        return render_template("error.html", code=500, title="DB Error", message="Проблем с базата данни."), 500

    def handle_unexpected(err: Exception):
        app.logger.exception("Unexpected Error: %s", err)
        if wants_json_response():
            return jsonify({"error": "InternalServerError", "message": "Вътрешна грешка."}), 500
        return render_template("error.html", code=500, title="Error", message="Вътрешна грешка на сървъра."), 500

    app.register_error_handler(HTTPException, handle_http)
    app.register_error_handler(SQLAlchemyError, handle_db)
    app.register_error_handler(Exception, handle_unexpected)

def create_app(config_name: str | None = None) -> Flask:
    project_root = Path(__file__).resolve().parent.parent
    app = Flask(__name__, template_folder=str(Path(__file__).resolve().parent / "templates"), static_folder=str(project_root / "static"))
    cfg = get_config(config_name or os.environ.get("FLASK_ENV"))
    app.config.from_object(cfg)
    if app.config.get("SESSION_COOKIE_SECURE") and app.config["SECRET_KEY"] == "dev-secret-key-change-me":
        raise RuntimeError("Set SECRET_KEY in .env before starting in production.")

    upload_path = Path(app.config["UPLOAD_FOLDER"])
    if not upload_path.is_absolute():
        upload_path = project_root / upload_path
    upload_path.mkdir(parents=True, exist_ok=True)
    app.config["UPLOAD_FOLDER"] = str(upload_path)

    configure_logging(app)
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)

    from app import models  # noqa: F401
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Моля, влезте в профила си."

    @login_manager.unauthorized_handler
    def handle_unauthorized():
        if request.path.startswith("/api/"):
            return jsonify({"error": "AuthenticationRequired"}), 401
        return redirect(url_for("auth.login"))

    for bp in [main_bp, auth_bp, prediction_bp, history_bp]:
        app.register_blueprint(bp)

    @app.cli.command("init-db")
    def init_db_command():
        db.create_all()
        print("Database tables created.")

    register_error_handlers(app)
    return app
