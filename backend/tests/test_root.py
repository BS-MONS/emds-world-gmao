from fastapi.testclient import TestClient
from app.main import app


def test_home():
    client = TestClient(app)
    resp = client.get("/")
    assert resp.status_code == 200
    content_type = resp.headers.get("content-type", "")
    if "application/json" in content_type:
        assert "EMDS World" in resp.json().get("message", "")
    else:
        assert "<div id=\"root\"></div>" in resp.text


def test_health_check():
    response = TestClient(app).get("/api/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "EMDS World API",
        "version": "1.0",
    }
