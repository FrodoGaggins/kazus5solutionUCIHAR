from flask import Blueprint, jsonify, render_template, request
from flask_login import current_user, login_required
from app.schemas.prediction_schema import serialize_prediction
from app.services.history_service import get_prediction_history

history_bp = Blueprint("history", __name__)

@history_bp.get("/history")
@login_required
def history_page():
    items = get_prediction_history(current_user.id)
    if request.args.get("format") == "json":
        return jsonify({"predictions": [serialize_prediction(p) for p in items]}), 200
    return render_template("history.html", predictions=items)
