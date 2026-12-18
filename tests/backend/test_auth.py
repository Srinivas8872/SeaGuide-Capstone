import sys
from datetime import timedelta
from pathlib import Path

import pytest
from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

# Ensure backend/ is importable when pytest runs from project root
BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.security import create_access_token, decode_access_token, verify_password  # noqa: E402
from app.db.init_db import init_db  # noqa: E402
from app.db.session import create_db_engine, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models.user import User, UserRole  # noqa: E402
from app.modules.auth.dependencies import require_roles  # noqa: E402


@pytest.fixture()
def auth_client(monkeypatch, tmp_path: Path):
    """Provide a TestClient backed by an isolated temporary SQLite database."""
    db_file = tmp_path / "test_auth.db"
    test_engine = create_db_engine(f"sqlite:///{db_file.as_posix()}")
    TestSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine,
        class_=Session,
    )
    init_db(target_engine=test_engine)

    def override_get_db():
        db = TestSessionLocal()
        try:
            yield db
        finally:
            db.close()

    monkeypatch.setattr("app.main.init_db", lambda: init_db(target_engine=test_engine))
    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as client:
            yield client, TestSessionLocal
    finally:
        app.dependency_overrides.clear()
        test_engine.dispose()


def test_register_success_and_default_employee_role(auth_client):
    client, _ = auth_client
    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Ada Lovelace",
            "email": "Ada@SeaGuide.local",
            "password": "StrongPassword123!",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["full_name"] == "Ada Lovelace"
    assert data["email"] == "ada@seaguide.local"
    assert data["role"] == "Employee"
    assert data["is_active"] is True
    assert "hashed_password" not in data
    assert "password" not in data


def test_register_duplicate_email_rejected(auth_client):
    client, _ = auth_client
    payload = {
        "full_name": "Grace Hopper",
        "email": "grace@seaguide.local",
        "password": "StrongPassword123!",
    }
    first = client.post("/api/auth/register", json=payload)
    assert first.status_code == 201

    duplicate = client.post(
        "/api/auth/register",
        json={**payload, "email": "GRACE@seaguide.local"},
    )
    assert duplicate.status_code == 409


def test_register_prevents_self_assigned_hr_or_admin_role(auth_client):
    client, _ = auth_client
    for attempted_role in ("Admin", "HR"):
        res = client.post(
            "/api/auth/register",
            json={
                "full_name": f"User {attempted_role}",
                "email": f"{attempted_role.lower()}@seaguide.local",
                "password": "StrongPassword123!",
                "role": attempted_role,
            },
        )
        assert res.status_code == 201
        assert res.json()["role"] == "Employee"


def test_password_is_hashed_in_database(auth_client):
    client, TestSessionLocal = auth_client
    raw_password = "MySecretPassword99!"
    res = client.post(
        "/api/auth/register",
        json={
            "full_name": "Alan Turing",
            "email": "alan@seaguide.local",
            "password": raw_password,
        },
    )
    assert res.status_code == 201

    with TestSessionLocal() as db:
        user = db.execute(select(User).where(User.email == "alan@seaguide.local")).scalar_one()
        assert user.hashed_password != raw_password
        assert verify_password(raw_password, user.hashed_password) is True
        assert verify_password("WrongPassword", user.hashed_password) is False


def test_login_success_and_protected_me_via_bearer_and_cookie(auth_client):
    client, _ = auth_client
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Margaret Hamilton",
            "email": "margaret@seaguide.local",
            "password": "ApolloPassword123!",
        },
    )

    login_res = client.post(
        "/api/auth/login",
        json={
            "email": "margaret@seaguide.local",
            "password": "ApolloPassword123!",
        },
    )
    assert login_res.status_code == 200
    body = login_res.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["user"]["email"] == "margaret@seaguide.local"
    assert "hashed_password" not in body["user"]
    assert "seaguide_access_token" in login_res.cookies
    assert "seaguide_csrf_token" in login_res.cookies

    # Access /api/auth/me using HttpOnly cookie
    me_cookie = client.get("/api/auth/me")
    assert me_cookie.status_code == 200
    assert me_cookie.json()["email"] == "margaret@seaguide.local"

    # Access /api/auth/me using explicit Bearer header
    client.cookies.clear()
    me_bearer = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {body['access_token']}"},
    )
    assert me_bearer.status_code == 200
    assert me_bearer.json()["email"] == "margaret@seaguide.local"


def test_login_invalid_password_rejected(auth_client):
    client, _ = auth_client
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Linus Torvalds",
            "email": "linus@seaguide.local",
            "password": "KernelPassword123!",
        },
    )

    res = client.post(
        "/api/auth/login",
        json={
            "email": "linus@seaguide.local",
            "password": "WrongPassword!",
        },
    )
    assert res.status_code == 401


def test_jwt_validation_and_expired_token_rejection(auth_client):
    client, _ = auth_client
    token = create_access_token(subject="42", role="Employee")
    payload = decode_access_token(token)
    assert payload["sub"] == "42"
    assert payload["role"] == "Employee"

    expired_token = create_access_token(
        subject="1",
        role="Employee",
        expires_delta=timedelta(minutes=-5),
    )
    with pytest.raises(ValueError):
        decode_access_token(expired_token)

    res_expired = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    assert res_expired.status_code == 401

    res_tampered = client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer invalid.jwt.token"},
    )
    assert res_tampered.status_code == 401


def test_unauthorized_access_rejected(auth_client):
    client, _ = auth_client
    res = client.get("/api/auth/me")
    assert res.status_code == 401


def test_role_based_dependency_foundation(auth_client):
    client, _ = auth_client

    @app.get("/api/auth/_test-hr-only")
    def _hr_only(user: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN))):
        return {"ok": True, "role": user.role.value}

    try:
        client.post(
            "/api/auth/register",
            json={
                "full_name": "Regular Employee",
                "email": "emp@seaguide.local",
                "password": "StrongPassword123!",
            },
        )
        login_res = client.post(
            "/api/auth/login",
            json={"email": "emp@seaguide.local", "password": "StrongPassword123!"},
        )
        token = login_res.json()["access_token"]
        forbidden = client.get(
            "/api/auth/_test-hr-only",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert forbidden.status_code == 403
    finally:
        app.router.routes = [r for r in app.router.routes if getattr(r, "path", None) != "/api/auth/_test-hr-only"]


def test_logout_csrf_and_cookie_clearing(auth_client):
    client, _ = auth_client
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Logout User",
            "email": "logout@seaguide.local",
            "password": "StrongPassword123!",
        },
    )
    login_res = client.post(
        "/api/auth/login",
        json={"email": "logout@seaguide.local", "password": "StrongPassword123!"},
    )
    csrf_token = login_res.cookies.get("seaguide_csrf_token")

    # Cookie logout without CSRF header should be rejected
    no_csrf = client.post("/api/auth/logout")
    assert no_csrf.status_code == 403

    # Cookie logout with matching CSRF header succeeds and clears session
    ok_logout = client.post("/api/auth/logout", headers={"X-CSRF-Token": csrf_token})
    assert ok_logout.status_code == 200
    assert client.get("/api/auth/me").status_code == 401
