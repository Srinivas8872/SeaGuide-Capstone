import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.security import create_access_token, hash_password  # noqa: E402
from app.db.init_db import init_db  # noqa: E402
from app.db.session import create_db_engine, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models.user import User, UserRole  # noqa: E402


@pytest.fixture()
def attendance_env(monkeypatch, tmp_path: Path):
    """Provide TestClient + isolated SQLite DB + controllable UTC clock."""
    db_file = tmp_path / "test_attendance.db"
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

    clock = {"now": datetime(2026, 12, 16, 3, 30, 0, tzinfo=timezone.utc)}  # 09:00 AM IST

    monkeypatch.setattr("app.main.init_db", lambda: init_db(target_engine=test_engine))
    monkeypatch.setattr("app.modules.attendance.service._utcnow", lambda: clock["now"])
    app.dependency_overrides[get_db] = override_get_db

    with TestSessionLocal() as db:
        hr_user = User(
            full_name="HR Manager",
            email="hr@seaguide.local",
            hashed_password=hash_password("Password123!"),
            role=UserRole.HR,
        )
        admin_user = User(
            full_name="Admin User",
            email="admin@seaguide.local",
            hashed_password=hash_password("Password123!"),
            role=UserRole.ADMIN,
        )
        emp1 = User(
            full_name="Employee One",
            email="emp1@seaguide.local",
            hashed_password=hash_password("Password123!"),
            role=UserRole.EMPLOYEE,
        )
        emp2 = User(
            full_name="Employee Two",
            email="emp2@seaguide.local",
            hashed_password=hash_password("Password123!"),
            role=UserRole.EMPLOYEE,
        )
        db.add_all([hr_user, admin_user, emp1, emp2])
        db.commit()
        for u in (hr_user, admin_user, emp1, emp2):
            db.refresh(u)

        tokens = {
            "hr": create_access_token(str(hr_user.id), hr_user.role.value),
            "admin": create_access_token(str(admin_user.id), admin_user.role.value),
            "emp1": create_access_token(str(emp1.id), emp1.role.value),
            "emp2": create_access_token(str(emp2.id), emp2.role.value),
        }
        ids = {"hr": hr_user.id, "admin": admin_user.id, "emp1": emp1.id, "emp2": emp2.id}

    try:
        with TestClient(app) as client:
            yield client, tokens, ids, clock
    finally:
        app.dependency_overrides.clear()
        test_engine.dispose()


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_start_work_and_prevent_multiple_active_sessions(attendance_env):
    client, tokens, _, _ = attendance_env

    first = client.post("/api/attendance/start-work", headers=_auth(tokens["emp1"]))
    assert first.status_code == 201
    assert first.json()["status"] == "In Progress"

    second = client.post("/api/attendance/start-work", headers=_auth(tokens["emp1"]))
    assert second.status_code == 409


def test_invalid_break_and_end_work_state_transitions(attendance_env):
    client, tokens, _, _ = attendance_env

    # Cannot start break, end break, or end work without an active session
    assert client.post("/api/attendance/start-break", headers=_auth(tokens["emp1"])).status_code == 400
    assert client.post("/api/attendance/end-break", headers=_auth(tokens["emp1"])).status_code == 400
    assert client.post("/api/attendance/end-work", headers=_auth(tokens["emp1"])).status_code == 400

    # Start work
    assert client.post("/api/attendance/start-work", headers=_auth(tokens["emp1"])).status_code == 201
    # Cannot end break when not on break
    assert client.post("/api/attendance/end-break", headers=_auth(tokens["emp1"])).status_code == 400

    # Start break
    assert client.post("/api/attendance/start-break", headers=_auth(tokens["emp1"])).status_code == 201
    # Cannot start a second break while already on break
    assert client.post("/api/attendance/start-break", headers=_auth(tokens["emp1"])).status_code == 409
    # Cannot end work while a break is active
    assert client.post("/api/attendance/end-work", headers=_auth(tokens["emp1"])).status_code == 409


def test_multiple_breaks_and_exact_working_duration_calculation(attendance_env):
    client, tokens, _, clock = attendance_env

    # Start Work at 09:00 AM IST (03:30 UTC)
    clock["now"] = datetime(2026, 12, 16, 3, 30, 0, tzinfo=timezone.utc)
    assert client.post("/api/attendance/start-work", headers=_auth(tokens["emp1"])).status_code == 201

    # Break 1: 01:00 PM - 01:20 PM IST (20 minutes = 1200s)
    clock["now"] = datetime(2026, 12, 16, 7, 30, 0, tzinfo=timezone.utc)
    assert client.post("/api/attendance/start-break", headers=_auth(tokens["emp1"])).status_code == 201
    clock["now"] = datetime(2026, 12, 16, 7, 50, 0, tzinfo=timezone.utc)
    b1 = client.post("/api/attendance/end-break", headers=_auth(tokens["emp1"]))
    assert b1.status_code == 200
    assert b1.json()["duration_seconds"] == 1200

    # Break 2: 04:00 PM - 04:10 PM IST (10 minutes = 600s)
    clock["now"] = datetime(2026, 12, 16, 10, 30, 0, tzinfo=timezone.utc)
    assert client.post("/api/attendance/start-break", headers=_auth(tokens["emp1"])).status_code == 201
    clock["now"] = datetime(2026, 12, 16, 10, 40, 0, tzinfo=timezone.utc)
    b2 = client.post("/api/attendance/end-break", headers=_auth(tokens["emp1"]))
    assert b2.status_code == 200
    assert b2.json()["duration_seconds"] == 600

    # End Work at 06:00 PM IST (12:30 UTC) -> Total = 9h (32400s), Breaks = 30m (1800s), Actual = 8h30m (30600s)
    clock["now"] = datetime(2026, 12, 16, 12, 30, 0, tzinfo=timezone.utc)
    end_res = client.post("/api/attendance/end-work", headers=_auth(tokens["emp1"]))
    assert end_res.status_code == 200
    data = end_res.json()
    assert data["status"] == "Completed"
    assert data["total_duration_seconds"] == 32400
    assert data["total_break_seconds"] == 1800
    assert data["actual_work_seconds"] == 30600
    assert len(data["breaks"]) == 2

    # Today & Weekly summaries match
    today = client.get("/api/attendance/today", headers=_auth(tokens["emp1"])).json()
    assert today["actual_work_seconds"] == 30600
    assert today["total_break_seconds"] == 1800

    weekly = client.get("/api/attendance/weekly-summary", headers=_auth(tokens["emp1"])).json()
    assert weekly["actual_work_seconds"] == 30600
    assert weekly["working_days"] == ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]


def test_employee_data_isolation_and_hr_admin_access(attendance_env):
    client, tokens, ids, clock = attendance_env

    # emp1 records a session
    clock["now"] = datetime(2026, 12, 16, 3, 30, 0, tzinfo=timezone.utc)
    client.post("/api/attendance/start-work", headers=_auth(tokens["emp1"]))
    clock["now"] = datetime(2026, 12, 16, 5, 30, 0, tzinfo=timezone.utc)
    client.post("/api/attendance/end-work", headers=_auth(tokens["emp1"]))

    # emp2 sees empty history and cannot access HR endpoints
    emp2_history = client.get("/api/attendance/history", headers=_auth(tokens["emp2"])).json()
    assert len(emp2_history) == 0

    for hr_url in (
        "/api/attendance/hr/employees",
        f"/api/attendance/hr/employees/{ids['emp1']}/history",
        "/api/attendance/hr/reports",
    ):
        assert client.get(hr_url, headers=_auth(tokens["emp1"])).status_code == 403
        assert client.get(hr_url, headers=_auth(tokens["emp2"])).status_code == 403

    # HR & Admin can view employee attendance records
    hr_reports = client.get("/api/attendance/hr/reports", headers=_auth(tokens["hr"]))
    assert hr_reports.status_code == 200
    assert hr_reports.json()["total_employees"] == 2

    admin_emp_hist = client.get(
        f"/api/attendance/hr/employees/{ids['emp1']}/history",
        headers=_auth(tokens["admin"]),
    )
    assert admin_emp_hist.status_code == 200
    assert len(admin_emp_hist.json()["sessions"]) == 1
    assert admin_emp_hist.json()["sessions"][0]["actual_work_seconds"] == 7200

    # Invalid employee ID returns 404
    assert (
        client.get("/api/attendance/hr/employees/99999/history", headers=_auth(tokens["hr"])).status_code
        == 404
    )
