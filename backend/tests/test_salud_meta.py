from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_salud_meta():
    r = client.get("/api/salud/meta")
    assert r.status_code == 200
    body = r.json()
    assert body["plmn"] == "00101"
    assert body["gnbs"] == ["gnb0"]
    assert body["telemetry_interval_ms"] == 1000
    assert body["lab_name"] == "ARM-LAB"
    assert body["version"] == "0.1.0"
