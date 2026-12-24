import os
from pathlib import Path

# Point the app at a throwaway SQLite file before any app module is imported,
# so tests never read or write the real development database (gmao.db).
_TEST_DB_PATH = Path(__file__).resolve().parent / "test_gmao.db"
_TEST_DB_PATH.unlink(missing_ok=True)
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB_PATH.as_posix()}"
os.environ.setdefault("SECRET_KEY", "test-secret-key")
os.environ.setdefault("GMAO_2FA_ENABLED", "false")

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="session")
def client():
    from app.main import app
    from app.core.database import engine

    with TestClient(app) as test_client:
        yield test_client

    # Windows keeps a file lock on the SQLite file until pooled connections
    # are released; dispose the engine first so cleanup doesn't fail the run.
    engine.dispose()
    try:
        _TEST_DB_PATH.unlink(missing_ok=True)
    except OSError:
        pass


@pytest.fixture(scope="session")
def admin_token(client):
    response = client.post("/api/auth/login", data={"username": "admin", "password": "admin"})
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


@pytest.fixture(scope="session")
def tech_token(client):
    response = client.post("/api/auth/login", data={"username": "tech1", "password": "tech"})
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}
