import sys
from datetime import date, datetime, timezone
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
def qa_env(monkeypatch, tmp_path: Path):
    db_file = tmp_path / "test_qa_integration.db"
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

    clock = {"now": datetime(2026, 12, 17, 3, 30, 0, tzinfo=timezone.utc)}  # 09:00 AM IST
    monkeypatch.setattr("app.main.init_db", lambda: init_db(target_engine=test_engine))
    monkeypatch.setattr("app.modules.attendance.service._utcnow", lambda: clock["now"])
    monkeypatch.setattr("app.mcp.tools.get_mcp_db", lambda: TestSessionLocal())
    app.dependency_overrides[get_db] = override_get_db

    with TestSessionLocal() as db:
        admin = User(
            full_name="QA Admin",
            email="admin@qa.local",
            hashed_password=hash_password("AdminPass123!"),
            role=UserRole.ADMIN,
        )
        hr = User(
            full_name="QA HR",
            email="hr@qa.local",
            hashed_password=hash_password("HrPass123!"),
            role=UserRole.HR,
        )
        db.add_all([admin, hr])
        db.commit()
        db.refresh(admin)
        db.refresh(hr)
        tokens = {
            "admin": create_access_token(str(admin.id), admin.role.value),
            "hr": create_access_token(str(hr.id), hr.role.value),
        }

    try:
        with TestClient(app) as client:
            yield client, tokens, clock
    finally:
        app.dependency_overrides.clear()
        test_engine.dispose()


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_cross_module_employee_hr_admin_integration_and_security_matrix(qa_env):
    client, tokens, clock = qa_env

    # 1. Unauthenticated access rejected across protected endpoints
    for method, url in (
        ("GET", "/api/auth/me"),
        ("GET", "/api/auth/admin/users"),
        ("GET", "/api/learning/progress"),
        ("GET", "/api/attendance/status"),
        ("GET", "/api/timesheets/daily"),
        ("GET", "/api/agent/tools"),
    ):
        assert client.request(method, url).status_code == 401

    # 2. Employee registers (self-assigned Admin ignored -> Employee) & logs in
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "QA Employee",
            "email": "emp@qa.local",
            "password": "EmpPass123!",
            "role": "Admin",
        },
    )
    assert reg.status_code == 201
    assert reg.json()["role"] == "Employee"
    emp_id = reg.json()["id"]

    emp_login = client.post(
        "/api/auth/login",
        json={"email": "emp@qa.local", "password": "EmpPass123!"},
    )
    assert emp_login.status_code == 200
    emp_token = emp_login.json()["access_token"]

    # 3. Security matrix: Employee forbidden on HR/Admin, HR forbidden on Admin-only
    for url in (
        "/api/learning/hr/modules",
        "/api/attendance/hr/reports",
        "/api/timesheets/hr/daily",
        "/api/auth/admin/users",
        "/api/ai/quiz/drafts",
    ):
        assert client.get(url, headers=_auth(emp_token)).status_code == 403

    assert client.get("/api/auth/admin/users", headers=_auth(tokens["hr"])).status_code == 403
    admin_users = client.get("/api/auth/admin/users", headers=_auth(tokens["admin"]))
    assert admin_users.status_code == 200
    assert all("hashed_password" not in u for u in admin_users.json())

    # 4. Health endpoints never expose secrets
    for health_url in ("/api/ai/health", "/api/agent/health"):
        h = client.get(health_url)
        assert h.status_code == 200
        assert "groq_api_key" not in h.json()
        assert "secret_key" not in h.json()

    # 5. HR creates & assigns learning module -> Employee completes Theory -> Hands-on -> Quiz
    mod = client.post(
        "/api/learning/modules",
        json={
            "title": "QA Onboarding",
            "description": "End-to-end onboarding module.",
            "learning_objectives": ["Complete onboarding"],
            "passing_score": 70,
            "is_published": True,
            "theory_content": "Read all onboarding policies carefully.",
            "hands_on_content": "Verify workstation setup.",
            "quiz": {
                "title": "QA Quiz",
                "allow_retakes": True,
                "questions": [
                    {
                        "question_text": "Should you verify workstation setup?",
                        "order_index": 1,
                        "options": [
                            {"option_text": "Yes", "is_correct": True},
                            {"option_text": "No", "is_correct": False},
                        ],
                    }
                ],
            },
        },
        headers=_auth(tokens["hr"]),
    ).json()
    mod_id = mod["id"]
    assert (
        client.post(
            f"/api/learning/modules/{mod_id}/assign",
            json={"employee_ids": [emp_id]},
            headers=_auth(tokens["hr"]),
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/api/learning/modules/{mod_id}/stages/theory/complete",
            headers=_auth(emp_token),
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/api/learning/modules/{mod_id}/stages/hands_on/complete",
            headers=_auth(emp_token),
        ).status_code
        == 200
    )
    q1 = mod["quiz"]["questions"][0]
    q1_ok = next(o["id"] for o in q1["options"] if o["is_correct"])
    quiz_sub = client.post(
        f"/api/learning/modules/{mod_id}/quiz/submit",
        json={"answers": [{"question_id": q1["id"], "selected_option_id": q1_ok}]},
        headers=_auth(emp_token),
    )
    assert quiz_sub.status_code == 200
    assert quiz_sub.json()["passed"] is True

    # 6. Employee Attendance: Start Work -> Start Break -> End Break -> End Work (2h work, 30m break)
    clock["now"] = datetime(2026, 12, 17, 3, 30, 0, tzinfo=timezone.utc)
    assert client.post("/api/attendance/start-work", headers=_auth(emp_token)).status_code == 201
    clock["now"] = datetime(2026, 12, 17, 4, 30, 0, tzinfo=timezone.utc)
    assert client.post("/api/attendance/start-break", headers=_auth(emp_token)).status_code == 201
    clock["now"] = datetime(2026, 12, 17, 5, 0, 0, tzinfo=timezone.utc)
    assert client.post("/api/attendance/end-break", headers=_auth(emp_token)).status_code == 200
    clock["now"] = datetime(2026, 12, 17, 6, 0, 0, tzinfo=timezone.utc)
    end_att = client.post("/api/attendance/end-work", headers=_auth(emp_token))
    assert end_att.status_code == 200
    assert end_att.json()["actual_work_seconds"] == 7200  # 2h = 120m

    # 7. Employee Daily Timesheet: Create -> Add Entry -> Submit -> HR Approves
    ts = client.post(
        "/api/timesheets/daily",
        json={"work_date": "2026-12-17"},
        headers=_auth(emp_token),
    ).json()
    ts_id = ts["id"]
    assert ts["verified_attendance_minutes"] == 120
    assert (
        client.post(
            f"/api/timesheets/daily/{ts_id}/entries",
            json={
                "module_or_project": "QA Onboarding",
                "task_title": "Completed QA Onboarding",
                "task_description": "Finished theory, hands-on, and quiz.",
                "hours": 2,
                "minutes": 0,
            },
            headers=_auth(emp_token),
        ).status_code
        == 201
    )
    assert (
        client.post(
            f"/api/timesheets/daily/{ts_id}/submit",
            json={"confirm_unaccounted_hours": False},
            headers=_auth(emp_token),
        ).status_code
        == 200
    )
    app_ts = client.post(
        f"/api/timesheets/hr/daily/{ts_id}/approve",
        json={"hr_comments": "Verified against attendance."},
        headers=_auth(tokens["hr"]),
    )
    assert app_ts.status_code == 200
    assert app_ts.json()["status"] == "Approved"

    # 8. Cookie-authenticated CSRF check on state-changing POST
    cookie_client = TestClient(app)
    cookie_client.post(
        "/api/auth/login",
        json={"email": "emp@qa.local", "password": "EmpPass123!"},
    )
    # Missing X-CSRF-Token header -> 403 Forbidden
    assert cookie_client.post("/api/auth/logout").status_code == 403
