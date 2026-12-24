from conftest import auth_headers


def test_login_success(client):
    response = client.post("/api/auth/login", data={"username": "admin", "password": "admin"})
    assert response.status_code == 200
    body = response.json()
    assert body["access_token"]
    assert body["username"] == "admin"
    assert body["role"] == "Admin"


def test_login_wrong_password(client):
    response = client.post("/api/auth/login", data={"username": "admin", "password": "not-the-password"})
    assert response.status_code == 401


def test_login_unknown_user(client):
    response = client.post("/api/auth/login", data={"username": "does-not-exist", "password": "x"})
    assert response.status_code == 401


def test_me_requires_token(client):
    response = client.get("/api/auth/me")
    assert response.status_code == 401


def test_me_with_valid_token(client, admin_token):
    response = client.get("/api/auth/me", headers=auth_headers(admin_token))
    assert response.status_code == 200
    assert response.json()["username"] == "admin"


def test_me_rejects_garbage_token(client):
    response = client.get("/api/auth/me", headers=auth_headers("not-a-real-token"))
    assert response.status_code == 401


def test_register_requires_admin_role(client, tech_token):
    response = client.post(
        "/api/auth/register",
        headers=auth_headers(tech_token),
        json={
            "username": "should-not-be-created",
            "email": "nope@example.com",
            "full_name": "Nope",
            "password": "whatever123",
            "role_id": 1,
        },
    )
    assert response.status_code == 403


def test_register_requires_token_at_all(client):
    response = client.post(
        "/api/auth/register",
        json={
            "username": "should-not-be-created-2",
            "email": "nope2@example.com",
            "full_name": "Nope",
            "password": "whatever123",
            "role_id": 1,
        },
    )
    assert response.status_code == 401


def test_session_revocation_persists_across_lookups(client, admin_token):
    from app.core import auth as core_auth
    from app.core.database import SessionLocal
    from app.core.security import is_session_revoked
    from jose import jwt

    # Use a token from a fresh login rather than the shared, session-scoped
    # `admin_token` fixture: revoking it here would otherwise invalidate it
    # for every other test in this session that reuses that fixture.
    login = client.post("/api/auth/login", data={"username": "admin", "password": "admin"})
    scoped_token = login.json()["access_token"]
    payload = jwt.decode(scoped_token, core_auth.SECRET_KEY, algorithms=[core_auth.ALGORITHM])
    session_id = payload["sid"]

    db = SessionLocal()
    try:
        assert is_session_revoked(db, session_id) is False
    finally:
        db.close()

    revoke_response = client.post(
        "/api/admin/security/sessions/revoke",
        params={"session_id": session_id},
        headers=auth_headers(admin_token),
    )
    assert revoke_response.status_code == 200

    # A fresh DB session (simulating a different worker process) must see
    # the revocation too, since it is no longer only an in-memory set.
    db = SessionLocal()
    try:
        assert is_session_revoked(db, session_id) is True
    finally:
        db.close()

    # The revoked token itself should now be rejected, while the shared
    # `admin_token` fixture (a different session) still works normally.
    me_response = client.get("/api/auth/me", headers=auth_headers(scoped_token))
    assert me_response.status_code == 401
    still_valid = client.get("/api/auth/me", headers=auth_headers(admin_token))
    assert still_valid.status_code == 200


def test_login_rate_limit_returns_429_after_threshold(client):
    from app.core.rate_limit import limiter

    last_status = None
    for _ in range(15):
        last_status = client.post(
            "/api/auth/login", data={"username": "admin", "password": "wrong"}
        ).status_code
        if last_status == 429:
            break

    assert last_status == 429

    # Don't leak quota consumption into any other test that shares this
    # session-scoped client and hits the same rate-limited routes.
    limiter.reset()
