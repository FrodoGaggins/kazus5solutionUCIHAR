from flask import Blueprint, current_app, jsonify, request
from flask_login import current_user, login_required
from app.schemas.prediction_schema import serialize_prediction
from app.services.model_service import get_gait_predictor
from app.services.prediction_service import get_prediction_for_user, infer_live_recording

prediction_bp = Blueprint("prediction", __name__)

@prediction_bp.post("/api/predictions/infer")
@login_required
def api_infer_prediction():
    payload = request.get_json(silent=True)
    if payload is None: return jsonify({"error": "InvalidJSON"}), 400
    try:
        predictor = get_gait_predictor()
    except FileNotFoundError:
        return jsonify({"error": "ModelUnavailable", "message": "Обученият модел не е инсталиран на сървъра."}), 503
    status, errors, prediction, result = infer_live_recording(
        current_user.id, payload, predictor, current_app.config["UPLOAD_FOLDER"]
    )
    if status == "bad_request": return jsonify({"errors": errors}), 400
    return jsonify({
        "prediction": serialize_prediction(prediction),
        "scores": result["scores"],
        "threshold": predictor.unknown_threshold,
    }), 201

@prediction_bp.get("/api/predictions/example")
@login_required
def api_example_prediction():
    try:
        predictor = get_gait_predictor()
    except FileNotFoundError:
        return jsonify({"error": "ModelUnavailable", "message": "Обученият модел не е инсталиран на сървъра."}), 503

    examples = predictor.preprocessing.get("test_examples", [])
    if not examples or not isinstance(examples[0], dict):
        return jsonify({"error": "ExampleUnavailable", "message": "Няма наличен тестов пример."}), 503

    example = examples[0]
    try:
        result = predictor.predict_window(example["raw_window"])
        expected_model_person_id = int(example["expected_person_id"])
    except (KeyError, TypeError, ValueError):
        current_app.logger.exception("Invalid reference example in model metadata")
        return jsonify({"error": "ExampleUnavailable", "message": "Тестовият пример е невалиден."}), 503

    return jsonify({
        "predicted_person": result["predicted_person"],
        "confidence": result["confidence"],
        "is_unknown": result["is_unknown"],
        "scores": result["scores"],
        "threshold": predictor.unknown_threshold,
        "expected_model_person_id": expected_model_person_id,
    }), 200

@prediction_bp.get("/api/predictions/<int:prediction_id>")
@login_required
def api_get_prediction(prediction_id: int):
    status, pred = get_prediction_for_user(prediction_id, current_user.id)
    if status == "not_found": return jsonify({"error": "NotFound"}), 404
    if status == "forbidden": return jsonify({"error": "Forbidden"}), 403
    return jsonify({"prediction": serialize_prediction(pred)}), 200
