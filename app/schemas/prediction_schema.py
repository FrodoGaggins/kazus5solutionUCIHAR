import math

def validate_prediction_payload(payload: dict) -> tuple[bool, list[str], dict | None]:
    if not isinstance(payload, dict): return False, ["Очаква се JSON обект."], None
    rec_id, conf, is_unk, person = payload.get("recording_id"), payload.get("confidence"), payload.get("is_unknown"), payload.get("predicted_person")
    if isinstance(rec_id, bool) or not isinstance(rec_id, int) or rec_id <= 0: return False, ["Невалиден recording_id."], None
    if isinstance(conf, bool) or not isinstance(conf, (int, float)) or not math.isfinite(float(conf)) or not (0.0 <= float(conf) <= 1.0):
        return False, ["Невалиден confidence (0.0 - 1.0)."], None
    if not isinstance(is_unk, bool): return False, ["is_unknown трябва да е boolean."], None
    if is_unk and person is not None: return False, ["predicted_person трябва да е null при is_unknown=true."], None
    if not is_unk and (isinstance(person, bool) or not isinstance(person, int) or not (1 <= person <= 30)):
        return False, ["predicted_person трябва да е 1..30."], None
    return True, [], {"recording_id": int(rec_id), "predicted_person": None if is_unk else int(person), "confidence": float(conf), "is_unknown": is_unk}

def serialize_prediction(prediction) -> dict:
    return {"id": prediction.id, "recording_id": prediction.recording_id, "predicted_person": prediction.predicted_person, "confidence": prediction.confidence, "is_unknown": prediction.is_unknown, "created_at": prediction.created_at.isoformat() if prediction.created_at else None}
