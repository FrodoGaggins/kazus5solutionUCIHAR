from pathlib import Path

import app.routes.prediction as prediction_routes
from app.config import resolve_database_url

def test_end_to_end(client, monkeypatch):
    class StubPredictor:
        unknown_threshold = 0.6

        def predict_window(self, window):
            assert window.shape == (128, 6)
            return {
                "predicted_person": 12,
                "confidence": 0.94,
                "is_unknown": False,
                "scores": [0.0] * 11 + [0.94] + [0.0] * 18,
            }

    monkeypatch.setattr(prediction_routes, "get_gait_predictor", lambda: StubPredictor())
    assert client.get("/health").status_code == 200
    assert client.get("/").status_code == 200
    assert client.get("/about-model").status_code == 200
    assert client.get("/dashboard").status_code == 302
    client.post("/register", data={"username": "user1", "email": "u1@test.com", "password": "password123", "password_confirm": "password123"})
    assert client.get("/dashboard").status_code == 200
    assert client.get("/history").status_code == 200
    assert client.get("/identify").status_code == 200
    channels = (
        "total_acc_x", "total_acc_y", "total_acc_z",
        "body_gyro_x", "body_gyro_y", "body_gyro_z",
    )
    samples = [
        {"timestamp": index * 20, **{channel: 0.1 for channel in channels}}
        for index in range(129)
    ]
    r_pred = client.post("/api/predictions/infer", json={"samples": samples})
    assert r_pred.status_code == 201
    pred_id = r_pred.get_json()["prediction"]["id"]
    client.post("/logout")
    client.post("/register", data={"username": "user2", "email": "u2@test.com", "password": "password123", "password_confirm": "password123"})
    assert client.get(f"/api/predictions/{pred_id}").status_code == 403


def test_inference_requires_login(client):
    response = client.post("/api/predictions/infer", json={"samples": []})
    assert response.status_code == 401


def test_missing_model_artifacts_return_service_unavailable(client, app, tmp_path):
    app.config["GAIT_ARTIFACT_DIR"] = str(tmp_path / "missing-artifacts")
    client.post("/register", data={
        "username": "model-user",
        "email": "model-user@test.com",
        "password": "password123",
        "password_confirm": "password123",
    })

    response = client.post("/api/predictions/infer", json={"samples": []})

    assert response.status_code == 503
    assert response.get_json()["error"] == "ModelUnavailable"


def test_reference_example_returns_model_result_without_persisting(client, monkeypatch):
    class StubPredictor:
        unknown_threshold = 0.6
        preprocessing = {
            "test_examples": [{"raw_window": [[0.0] * 6 for _ in range(128)], "expected_person_id": 9}]
        }

        def predict_window(self, window):
            assert len(window) == 128
            return {
                "predicted_person": 9,
                "confidence": 0.97,
                "is_unknown": False,
                "scores": [0.0] * 8 + [0.97] + [0.0] * 21,
            }

    monkeypatch.setattr(prediction_routes, "get_gait_predictor", lambda: StubPredictor())
    client.post("/register", data={
        "username": "example-user",
        "email": "example-user@test.com",
        "password": "password123",
        "password_confirm": "password123",
    })

    response = client.get("/api/predictions/example")

    assert response.status_code == 200
    body = response.get_json()
    assert body["predicted_person"] == body["expected_model_person_id"] == 9
    assert body["confidence"] == 0.97
    assert len(body["scores"]) == 30


def test_hosted_postgres_url_is_normalized(monkeypatch, tmp_path):
    monkeypatch.setenv("DATABASE_URL", "postgres://user:pass@db.example/gait?sslmode=require")
    assert resolve_database_url(Path(tmp_path) / "local.db") == (
        "postgresql+psycopg2://user:pass@db.example/gait?sslmode=require"
    )
