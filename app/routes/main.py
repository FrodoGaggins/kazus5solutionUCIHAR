from flask import Blueprint, jsonify, render_template, url_for
from flask_login import current_user, login_required
from app.services.history_service import get_prediction_history

main_bp = Blueprint("main", __name__)

@main_bp.get("/health")
def health_check(): return jsonify({"status": "ok", "service": "gait-identification"}), 200

@main_bp.get("/")
def index(): return render_template("pages/index.html")

@main_bp.get("/dashboard")
@login_required
def dashboard():
    recent_predictions = [
        {
            "label": "Непозната походка" if prediction.is_unknown else f"Човек {prediction.predicted_person}",
            "timestamp": prediction.created_at.strftime("%Y-%m-%d %H:%M"),
            "confidence": f"{prediction.confidence:.1%}",
        }
        for prediction in get_prediction_history(current_user.id)[:8]
    ]
    return render_template(
        "pages/dashboard.html",
        recent_predictions=recent_predictions,
        history_url=url_for("history.history_page"),
    )

@main_bp.get("/identify")
@login_required
def identify(): return render_template("pages/prediction.html")

@main_bp.get("/about-model")
def about_model(): return render_template("pages/about_model.html")
