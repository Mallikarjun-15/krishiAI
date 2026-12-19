"""End-to-end integration tests for KrishiAI backend, ML models, RAG, Auth/RBAC, and LangGraph."""

from __future__ import annotations

import io
import os
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

os.environ["USE_MONGOMOCK"] = "true"
os.environ["KERAS_HOME"] = str(PROJECT_ROOT / ".keras_cache")

from backend.app import create_app
from backend.config import Config
from backend.database.mongo import get_db, init_db, reset_db_cache
from backend.monitoring.change_detector import filter_new_notices
from backend.monitoring.notification_service import save_verified_notifications
from backend.services.translation import detect_language
from backend.utils.auth import hash_password


@pytest.fixture()
def client(tmp_path):
    """Fresh Flask test client backed by an isolated in-memory mongomock DB."""
    reset_db_cache()
    Config.USE_MONGOMOCK = True
    Config.CHROMA_PERSIST_DIR = str(tmp_path / "chroma_test")
    init_db(use_mock=True)

    app = create_app(testing=True, start_scheduler=False)
    with app.test_client() as test_client:
        yield test_client

    reset_db_cache()


def _register_and_login(client, email="farmer1@example.com", password="Password123!"):
    resp = client.post(
        "/api/auth/register",
        json={
            "name": "Ramesh Gowda",
            "email": email,
            "password": password,
            "preferred_language": "kn",
            "district": "Mandya",
            "state": "Karnataka",
        },
    )
    assert resp.status_code == 201, resp.get_json()
    return resp.get_json()


def test_health_and_model_metadata(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["status"] == "ok"
    assert data["database"]["status"] == "connected"
    assert data["models"]["crop_random_forest_ready"] is True

    crop_info = client.get("/api/crop/info").get_json()
    assert crop_info["model_ready"] is True
    assert len(crop_info["supported_crops"]) == 22


def test_auth_profile_and_admin_rbac(client):
    auth_data = _register_and_login(client)
    token = auth_data["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Duplicate registration rejected
    dup = client.post(
        "/api/auth/register",
        json={"name": "Dup", "email": "farmer1@example.com", "password": "Password123!"},
    )
    assert dup.status_code == 409

    # Profile retrieval and update
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.get_json()["profile"]["district"] == "Mandya"

    upd = client.put(
        "/api/auth/profile",
        headers=headers,
        json={"farm_size_acres": 4.5, "primary_crops": ["Ragi", "Tomato"]},
    )
    assert upd.status_code == 200
    assert upd.get_json()["profile"]["farm_size_acres"] == 4.5

    # Farmer cannot access admin endpoints
    forbidden = client.get("/api/admin/overview", headers=headers)
    assert forbidden.status_code == 403

    # Create admin user and verify access
    db = get_db()
    db.users.insert_one(
        {
            "name": "Admin User",
            "email": "admin@krishiai.local",
            "password_hash": hash_password("AdminPass123!"),
            "role": "admin",
            "preferred_language": "en",
        }
    )
    admin_login = client.post(
        "/api/auth/login",
        json={"email": "admin@krishiai.local", "password": "AdminPass123!"},
    )
    assert admin_login.status_code == 200
    admin_headers = {"Authorization": f"Bearer {admin_login.get_json()['access_token']}"}
    ok_admin = client.get("/api/admin/overview", headers=admin_headers)
    assert ok_admin.status_code == 200
    assert "counts" in ok_admin.get_json()


def test_crop_recommendation_and_pdf_report(client):
    # Invalid pH rejected
    bad = client.post(
        "/api/crop/recommend",
        json={"N": 90, "P": 42, "K": 43, "ph": 22.0, "temperature": 23, "humidity": 80, "rainfall": 200},
    )
    assert bad.status_code == 400

    good = client.post(
        "/api/crop/recommend",
        json={"N": 90, "P": 42, "K": 43, "ph": 6.5, "temperature": 21, "humidity": 82, "rainfall": 220},
    )
    assert good.status_code == 200
    body = good.get_json()
    assert body["recommended_crop"] == "rice"
    assert len(body["top_crops"]) == 3
    assert "indicative" in body["disclaimer"].lower()

    pdf_resp = client.get(f"/api/crop/report/{body['recommendation_id']}")
    assert pdf_resp.status_code == 200
    assert pdf_resp.data[:4] == b"%PDF"


def test_disease_prediction_and_validation(client):
    # Reject invalid image bytes
    bad = client.post(
        "/api/disease/predict",
        data={"image": (b"not-an-image", "fake.jpg")},
        content_type="multipart/form-data",
    )
    assert bad.status_code == 400

    model_path = Config.DISEASE_MODEL_DIR / "disease_efficientnetb0.keras"
    sample_dir = Config.DATASETS_DIR / "plantvillage" / "Potato___Early_blight"
    if not model_path.exists() or not sample_dir.exists():
        pytest.skip("Disease model still training or dataset absent.")

    sample_img = next(sample_dir.glob("*.jpg"))
    with open(sample_img, "rb") as fh:
        resp = client.post(
            "/api/disease/predict",
            data={"image": (fh, "leaf.jpg"), "language": "en"},
            content_type="multipart/form-data",
        )
    assert resp.status_code == 200, resp.get_json()
    data = resp.get_json()
    assert "crop" in data and "disease" in data
    assert 0.0 <= data["confidence"] <= 1.0
    assert "treatment" in data

    pdf_resp = client.get(f"/api/disease/report/{data['prediction_id']}")
    assert pdf_resp.status_code == 200
    assert pdf_resp.data[:4] == b"%PDF"


def test_government_rag_notifications_and_deduplication(client):
    auth = _register_and_login(client, email="govfarmer@example.com")
    headers = {"Authorization": f"Bearer {auth['access_token']}"}

    schemes = client.get("/api/government/schemes").get_json()
    assert len(schemes["schemes"]) >= 5

    rag = client.post(
        "/api/government/ask",
        json={"query": "How much benefit does PM-KISAN provide and what documents are needed?", "language": "en"},
    )
    assert rag.status_code == 200
    rag_body = rag.get_json()
    assert len(rag_body["citations"]) >= 1
    assert any("pmkisan.gov.in" in c["source_url"] for c in rag_body["citations"])

    # Test deduplication & read tracking
    db = get_db()
    notices = [
        {
            "title": "PM-KISAN 19th Installment e-KYC Advisory",
            "scheme_name": "PM-KISAN",
            "department": "Department of Agriculture",
            "category": "Income Support",
            "source_url": "https://pmkisan.gov.in/advisory-test",
            "published_date": "2026-12-01",
            "raw_text": "Farmers should complete mandatory e-KYC on pmkisan.gov.in.",
        }
    ]
    batch1 = filter_new_notices(db, notices)
    assert len(batch1) == 1
    save_verified_notifications(db, batch1)

    # Same notice must be deduplicated
    batch2 = filter_new_notices(db, notices)
    assert len(batch2) == 0

    unread = client.get("/api/government/notifications/unread", headers=headers).get_json()
    assert unread["unread_count"] == 1
    nid = unread["notifications"][0]["id"]

    mark = client.patch(f"/api/notifications/{nid}/read", headers=headers)
    assert mark.status_code == 200
    unread_after = client.get("/api/government/notifications/unread", headers=headers).get_json()
    assert unread_after["unread_count"] == 0


def test_langgraph_chatbot_routing_and_weather_mock(client):
    # Language detection check
    assert detect_language("ನನ್ನ ಟೊಮೆಟೊ ಎಲೆಗಳು ಹಳದಿಯಾಗಿವೆ") == "kn"
    assert detect_language("मेरी फसल के लिए कौन सी योजना है?") == "hi"
    assert detect_language("Will it rain tomorrow?") == "en"

    # Disease question without image asks for image
    r1 = client.post("/api/chat", json={"message": "What disease is affecting my tomato plant?"})
    assert r1.status_code == 200
    assert "disease" in r1.get_json()["intents"]

    # Government scheme question invokes RAG
    r2 = client.post("/api/chat", json={"message": "Am I eligible for PM-KISAN?"})
    assert r2.status_code == 200
    assert "government" in r2.get_json()["intents"]
    assert len(r2.get_json()["citations"]) >= 1

    # Weather agent integration with mocked Open-Meteo response
    mock_weather = {
        "location": "Mandya, Karnataka, India",
        "latitude": 12.52,
        "longitude": 76.89,
        "timezone": "Asia/Kolkata",
        "retrieved_at": "2026-12-18T05:30:00+00:00",
        "source": "Open-Meteo API",
        "current": {
            "temperature_c": 27.5,
            "humidity_pct": 62,
            "rainfall_mm": 0.0,
            "wind_speed_kmh": 7.5,
            "condition": "Partly cloudy",
        },
        "forecast": [],
        "advisories": {
            "spraying_suitable": True,
            "spraying_guidance": "Low wind window suitable for careful spraying.",
            "irrigation_guidance": "Check root moisture before irrigating.",
            "alerts": [],
        },
    }
    with patch("backend.agents.weather_agent.fetch_real_weather", return_value=mock_weather):
        r3 = client.post(
            "/api/chat",
            json={"message": "Will it rain tomorrow in Mandya? Should I spray today?", "location": "Mandya"},
        )
        assert r3.status_code == 200
        body = r3.get_json()
        assert "weather" in body["intents"]
        assert "Mandya" in body["response"]

        # Parallel multi-agent execution (weather + government in one prompt)
        r4 = client.post(
            "/api/chat",
            json={
                "message": "Will it rain tomorrow in Mandya and how do I apply for PM-KISAN?",
                "location": "Mandya",
            },
        )
        assert r4.status_code == 200
        multi = r4.get_json()
        assert "weather" in multi["intents"]
        assert "government" in multi["intents"]
        assert "weather" in multi["agent_outputs"]
        assert "government" in multi["agent_outputs"]
        assert len(multi["citations"]) >= 1


def test_voice_endpoints_and_admin_monitoring_workflow(client, tmp_path):
    # Voice transcribe rejects missing audio
    missing = client.post("/api/voice/transcribe")
    assert missing.status_code == 400

    # Voice end-to-end ask with mocked Whisper + gTTS
    fake_mp3 = Config.AUDIO_CACHE_DIR / "test_reply.mp3"
    Config.AUDIO_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    fake_mp3.write_bytes(b"ID3" + b"\x00" * 200)

    with (
        patch(
            "backend.agents.orchestrator.transcribe_audio_bytes",
            return_value={
                "text": "Am I eligible for PM-KISAN?",
                "whisper_language": "en",
                "detected_language": "en",
                "language_probability": 0.99,
                "duration_sec": 1.8,
            },
        ),
        patch("backend.agents.chatbot_agent.synthesize_speech_file", return_value=fake_mp3),
    ):
        resp = client.post(
            "/api/voice/ask",
            data={"audio": (io.BytesIO(b"RIFF....WAVE"), "query.wav"), "language": "en"},
            content_type="multipart/form-data",
        )
        assert resp.status_code == 200
        body = resp.get_json()
        assert body["transcript"] == "Am I eligible for PM-KISAN?"
        assert "government" in body["intents"]
        assert body["audio_url"] == "/api/voice/audio/test_reply.mp3"

        audio_resp = client.get(body["audio_url"])
        assert audio_resp.status_code == 200

    # Admin monitoring manual run & toggle workflow
    db = get_db()
    db.users.insert_one(
        {
            "name": "Admin",
            "email": "monadmin@krishiai.local",
            "password_hash": hash_password("AdminPass123!"),
            "role": "admin",
            "preferred_language": "en",
        }
    )
    login = client.post(
        "/api/auth/login",
        json={"email": "monadmin@krishiai.local", "password": "AdminPass123!"},
    ).get_json()
    admin_headers = {"Authorization": f"Bearer {login['access_token']}"}

    mocked_source_res = {
        "source_id": "pmkisan",
        "source_name": "PM-KISAN Portal",
        "source_url": "https://pmkisan.gov.in/",
        "status": "success",
        "checked_at": "2026-12-18T02:30:00+00:00",
        "notices": [
            {
                "title": "PM-KISAN Farmer Registry & e-KYC Deadline Extension Notice",
                "scheme_name": "PM-KISAN",
                "department": "PM-KISAN Portal",
                "category": "Income Support",
                "source_url": "https://pmkisan.gov.in/notice-2026",
                "portal_url": "https://pmkisan.gov.in/",
                "published_date": "2026-12-18",
                "raw_text": "PM-KISAN Farmer Registry & e-KYC Deadline Extension Notice",
            }
        ],
        "error": None,
    }
    with patch("backend.monitoring.scheduler.fetch_source_notices", return_value=mocked_source_res):
        run_resp = client.post("/api/government/monitoring/run", headers=admin_headers)
        assert run_resp.status_code == 200
        run_data = run_resp.get_json()
        assert run_data["log"]["new_updates_detected"] == 1

    toggle_resp = client.post(
        "/api/admin/monitoring/toggle",
        headers=admin_headers,
        json={"enabled": False},
    )
    assert toggle_resp.status_code == 200
    assert toggle_resp.get_json()["enabled"] is False

    logs_resp = client.get("/api/admin/monitoring/logs", headers=admin_headers)
    assert logs_resp.status_code == 200
    assert len(logs_resp.get_json()["logs"]) >= 1
