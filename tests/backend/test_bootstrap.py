import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.security import decode_access_token, verify_password  # noqa: E402
from app.db.init_db import init_db  # noqa: E402
from app.db.session import create_db_engine, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models.user import UserRole  # noqa: E402
from app.modules.auth.bootstrap import (  # noqa: E402
    BootstrapAlreadyExistsError,
    bootstrap_initial_admin,
)


@pytest.fixture()
def bootstrap_env(monkeypatch, tmp_path: Path):
    db_file = tmp_path / "test_bootstrap.db"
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


def test_initial_admin_bootstrap_login_jwt_and_rbac(bootstrap_env):
    client, TestSessionLocal = bootstrap_env

    # 1. Invalid inputs rejected
    with TestSessionLocal() as db:
        with pytest.raises(ValueError):
            bootstrap_initial_admin(db, "Admin", "admin@seaguide.local", "short", UserRole.ADMIN)
        with pytest.raises(ValueError):
            bootstrap_initial_admin(db, "Admin", "bad-email", "StrongPass123!", UserRole.ADMIN)
        with pytest.raises(ValueError):
            bootstrap_initial_admin(db, "Admin", "admin@seaguide.local", "StrongPass123!", UserRole.EMPLOYEE)

        # 2. Successful initial Admin bootstrap
        admin = bootstrap_initial_admin(
            db=db,
            full_name="Initial Admin",
            email="Admin@SeaGuide.local",
            password="StrongAdminPassword123!",
            role=UserRole.ADMIN,
        )
        assert admin.email == "admin@seaguide.local"
        assert admin.role == UserRole.ADMIN
        assert admin.hashed_password != "StrongAdminPassword123!"
        assert verify_password("StrongAdminPassword123!", admin.hashed_password) is True

        # 3. Duplicate bootstrap is refused (whether Admin or HR)
        with pytest.raises(BootstrapAlreadyExistsError):
            bootstrap_initial_admin(
                db=db,
                full_name="Second HR",
                email="hr2@seaguide.local",
                password="StrongPassword123!",
                role=UserRole.HR,
            )

    # 4. Invalid login rejected
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "admin@seaguide.local", "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401

    # 5. Valid Admin login returns JWT with role="Admin"
    login_res = client.post(
        "/api/auth/login",
        json={"email": "admin@seaguide.local", "password": "StrongAdminPassword123!"},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    assert login_res.json()["user"]["role"] == "Admin"
    assert decode_access_token(token)["role"] == "Admin"

    # 6. Admin can access HR/Admin endpoints
    admin_headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/learning/hr/modules", headers=admin_headers).status_code == 200
    assert client.get("/api/attendance/hr/reports", headers=admin_headers).status_code == 200
    assert client.get("/api/timesheets/hr/daily", headers=admin_headers).status_code == 200

    # 7. Public registration still defaults to Employee and cannot access HR endpoints
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Normal Employee",
            "email": "emp@seaguide.local",
            "password": "StrongEmployeePassword123!",
            "role": "Admin",
        },
    )
    assert reg.status_code == 201
    assert reg.json()["role"] == "Employee"

    emp_login = client.post(
        "/api/auth/login",
        json={"email": "emp@seaguide.local", "password": "StrongEmployeePassword123!"},
    )
    emp_headers = {"Authorization": f"Bearer {emp_login.json()['access_token']}"}
    assert client.get("/api/learning/hr/modules", headers=emp_headers).status_code == 403
    assert client.get("/api/attendance/hr/reports", headers=emp_headers).status_code == 403
    assert client.get("/api/timesheets/hr/daily", headers=emp_headers).status_code == 403
