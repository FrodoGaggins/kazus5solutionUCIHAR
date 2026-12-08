import math

EXPECTED_CHANNELS = (
    "total_acc_x",
    "total_acc_y",
    "total_acc_z",
    "body_gyro_x",
    "body_gyro_y",
    "body_gyro_z",
)

def validate_sensor_window(payload: dict) -> list[str]:
    if not isinstance(payload, dict) or not isinstance(payload.get("samples"), list): return ["Липсват samples."]
    samples = payload["samples"]
    if not (100 <= len(samples) <= 160): return ["Броят отчитания трябва да е около 128."]
    timestamps = []
    for i, item in enumerate(samples):
        if not isinstance(item, dict): return [f"Невалиден обект #{i}."]
        for ch in EXPECTED_CHANNELS:
            v = item.get(ch)
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(float(v)):
                return [f"Невалиден канал {ch} на #{i}."]
        ts = item.get("timestamp")
        if ts is None or isinstance(ts, bool) or not isinstance(ts, (int, float)) or not math.isfinite(float(ts)):
            return [f"Невалиден timestamp на #{i}."]
        timestamps.append(float(ts))
    span = timestamps[-1] - timestamps[0]
    if span <= 0: return ["Времето трябва да нараства."]
    span_s = span / 1000.0 if span > 20.0 else span
    if not (1.8 <= span_s <= 3.5) or not (35.0 <= (len(timestamps) - 1) / span_s <= 65.0):
        return ["Несъвместима продължителност или честота на дискретизация (~50 Hz / 2.56s)."]
    return []
