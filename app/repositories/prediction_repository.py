from app.extensions import db
from app.models.prediction import Prediction
from app.models.recording import Recording

def create_prediction(recording_id: int, predicted_person: int | None, confidence: float, is_unknown: bool) -> Prediction:
    pred = Prediction(recording_id=recording_id, predicted_person=predicted_person, confidence=confidence, is_unknown=is_unknown)
    db.session.add(pred)
    return pred

def find_prediction_by_id(prediction_id: int) -> Prediction | None: return db.session.get(Prediction, prediction_id)
def list_predictions_for_recording(recording_id: int) -> list[Prediction]: return Prediction.query.filter_by(recording_id=recording_id).order_by(Prediction.created_at.desc()).all()
def list_prediction_history_for_user(user_id: int) -> list[Prediction]: return Prediction.query.join(Recording).filter(Recording.user_id == user_id).order_by(Prediction.created_at.desc()).all()
def delete_prediction(prediction: Prediction) -> None: db.session.delete(prediction)
