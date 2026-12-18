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
from app.models.user import User, UserRole  # noqa: E402
from app.modules.auth.bootstrap import bootstrap_initial_admin  # noqa: E402
from app.modules.auth.provision_hr import provision_hr_accounts  # noqa: E402


@pytest.fixture()
def role_auth_env(monkeypatch, tmp_path: Path):
    db_file = tmp_path / "test_role_auth.db"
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


def test_hr_provisioning_idempotency_limits_and_hashing(role_auth_env):
    _, TestSessionLocal = role_auth_env

    with TestSessionLocal() as db:
        # Bootstrap initial Admin first on a clean DB
        bootstrap_initial_admin(db, "Sys Admin", "admin@seaguide.local", "AdminPass123!", UserRole.ADMIN)

        # Provision 2 predefined HR accounts
        report = provision_hr_accounts(
            db,
            [
                ("HR One", "HR1@SeaGuide.local", "StrongHRPass1!"),
                ("HR Two", "hr2@seaguide.local", "StrongHRPass2!"),
            ],
        )
        assert [r["status"] for r in report] == ["created", "created"]

        hr1 = db.query(User).filter(User.email == "hr1@seaguide.local").one()
        assert hr1.role == UserRole.HR
        assert hr1.hashed_password != "StrongHRPass1!"
        assert verify_password("StrongHRPass1!", hr1.hashed_password) is True

        # Re-running with same email is idempotent and does NOT overwrite password
        repeat = provision_hr_accounts(
            db,
            [("HR One Updated", "hr1@seaguide.local", "DifferentPass99!")],
        )
        assert repeat[0]["status"] == "already_exists"
        db.refresh(hr1)
        assert verify_password("StrongHRPass1!", hr1.hashed_password) is True

        # Exceeding max 2 HR accounts is refused
        with pytest.raises(ValueError):
            provision_hr_accounts(
                db,
                [("HR Three", "hr3@seaguide.local", "StrongHRPass3!")],
            )

        # Email belonging to an Admin/Employee triggers requires_admin_review without overwriting
        conflict = provision_hr_accounts(
            db,
            [("Fake HR", "admin@seaguide.local", "NewPass123!")],
        )
        assert conflict[0]["status"] == "requires_admin_review"
        admin = db.query(User).filter(User.email == "admin@seaguide.local").one()
        assert admin.role == UserRole.ADMIN


def test_role_login_rbac_and_admin_only_separation(role_auth_env):
    client, TestSessionLocal = role_auth_env

    with TestSessionLocal() as db:
        bootstrap_initial_admin(db, "Sys Admin", "admin@seaguide.local", "AdminPass123!", UserRole.ADMIN)
        provision_hr_accounts(db, [("HR Lead", "hr@seaguide.local", "HrPass123!")])

    # Public registration still creates Employee
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Emp One",
            "email": "emp@seaguide.local",
            "password": "EmpPass123!",
        },
    )
    assert reg.status_code == 201
    assert reg.json()["role"] == "Employee"

    # Login all 3 roles and verify backend-assigned role in response & JWT
    emp_login = client.post("/api/auth/login", json={"email": "emp@seaguide.local", "password": "EmpPass123!"}).json()
    hr_login = client.post("/api/auth/login", json={"email": "hr@seaguide.local", "password": "HrPass123!"}).json()
    admin_login = client.post("/api/auth/login", json={"email": "admin@seaguide.local", "password": "AdminPass123!"}).json()

    assert emp_login["user"]["role"] == "Employee"
    assert hr_login["user"]["role"] == "HR"
    assert admin_login["user"]["role"] == "Admin"
    assert decode_access_token(emp_login["access_token"])["role"] == "Employee"
    assert decode_access_token(hr_login["access_token"])["role"] == "HR"
    assert decode_access_token(admin_login["access_token"])["role"] == "Admin"

    emp_h = {"Authorization": f"Bearer {emp_login['access_token']}"}
    hr_h = {"Authorization": f"Bearer {hr_login['access_token']}"}
    admin_h = {"Authorization": f"Bearer {admin_login['access_token']}"}

    # Employee cannot access HR or Admin endpoints
    assert client.get("/api/learning/hr/modules", headers=emp_h).status_code == 403
    assert client.get("/api/auth/admin/users", headers=emp_h).status_code == 403

    # HR can access HR endpoints but CANNOT access Admin-only endpoint
    assert client.get("/api/learning/hr/modules", headers=hr_h).status_code == 200
    assert client.get("/api/auth/admin/users", headers=hr_h).status_code == 403

    # Admin can access Admin-only endpoint and no password hashes are exposed
    users_res = client.get("/api/auth/admin/users", headers=admin_h)
    assert users_res.status_code == 200
    assert len(users_res.json()) == 3
    for u in users_res.json():
        assert "hashed_password" not in u
