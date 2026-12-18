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
from app.modules.attendance.models import WorkSession, WorkSessionStatus  # noqa: E402
from app.modules.learning.models import LearningModule, LearningProgress  # noqa: E402


@pytest.fixture()
def timesheet_env(monkeypatch, tmp_path: Path):
    """Provide TestClient + isolated SQLite DB + seeded users + completed attendance."""
    db_file = tmp_path / "test_timesheets.db"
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

    work_day = date(2026, 12, 16)
    with TestSessionLocal() as db:
        hr_user = User(
            full_name="HR Reviewer",
            email="hr@seaguide.local",
            hashed_password=hash_password("Password123!"),
            role=UserRole.HR,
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
        db.add_all([hr_user, emp1, emp2])
        db.commit()
        for u in (hr_user, emp1, emp2):
            db.refresh(u)

        # Completed attendance session for emp1: 4 hours actual work (14400s = 240m), 30m break
        db.add(
            WorkSession(
                employee_id=emp1.id,
                work_date=work_day,
                start_time=datetime(2026, 12, 16, 3, 30, tzinfo=timezone.utc),
                end_time=datetime(2026, 12, 16, 8, 0, tzinfo=timezone.utc),
                total_duration_seconds=16200,
                total_break_seconds=1800,
                actual_work_seconds=14400,
                status=WorkSessionStatus.COMPLETED,
            )
        )
        db.commit()

        tokens = {
            "hr": create_access_token(str(hr_user.id), hr_user.role.value),
            "emp1": create_access_token(str(emp1.id), emp1.role.value),
            "emp2": create_access_token(str(emp2.id), emp2.role.value),
        }
        ids = {"hr": hr_user.id, "emp1": emp1.id, "emp2": emp2.id}

    try:
        with TestClient(app) as client:
            yield client, TestSessionLocal, tokens, ids, work_day
    finally:
        app.dependency_overrides.clear()
        test_engine.dispose()


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_one_daily_timesheet_per_employee_per_date_and_crud_entries(timesheet_env):
    client, _, tokens, _, work_day = timesheet_env

    res = client.post(
        "/api/timesheets/daily",
        json={"work_date": work_day.isoformat()},
        headers=_auth(tokens["emp1"]),
    )
    assert res.status_code == 201
    ts_id = res.json()["id"]
    assert res.json()["verified_attendance_minutes"] == 240

    # Duplicate daily timesheet rejected
    dup = client.post(
        "/api/timesheets/daily",
        json={"work_date": work_day.isoformat()},
        headers=_auth(tokens["emp1"]),
    )
    assert dup.status_code == 409

    # Add two entries (1h 30m + 1h 00m = 150m = 2.50h)
    e1 = client.post(
        f"/api/timesheets/daily/{ts_id}/entries",
        json={
            "module_or_project": "SeaGuide Backend",
            "task_title": "API Implementation",
            "task_description": "Built daily timesheet routes.",
            "hours": 1,
            "minutes": 30,
        },
        headers=_auth(tokens["emp1"]),
    )
    assert e1.status_code == 201
    e2 = client.post(
        f"/api/timesheets/daily/{ts_id}/entries",
        json={
            "module_or_project": "Testing",
            "task_title": "Unit Tests",
            "task_description": "Added backend tests.",
            "hours": 1,
            "minutes": 0,
        },
        headers=_auth(tokens["emp1"]),
    )
    assert e2.status_code == 201
    assert e2.json()["total_minutes"] == 150
    assert e2.json()["total_hours_decimal"] == "2.50"
    assert e2.json()["unaccounted_minutes"] == 90

    # Update second entry to 1h 30m (total = 180m)
    entry2_id = e2.json()["entries"][1]["id"]
    upd = client.put(
        f"/api/timesheets/daily/{ts_id}/entries/{entry2_id}",
        json={"hours": 1, "minutes": 30},
        headers=_auth(tokens["emp1"]),
    )
    assert upd.status_code == 200
    assert upd.json()["total_minutes"] == 180

    # Delete second entry (total = 90m)
    dele = client.delete(
        f"/api/timesheets/daily/{ts_id}/entries/{entry2_id}",
        headers=_auth(tokens["emp1"]),
    )
    assert dele.status_code == 200
    assert dele.json()["total_minutes"] == 90


def test_attendance_validation_blocks_excess_hours_wrong_date_and_no_attendance(timesheet_env):
    client, _, tokens, _, work_day = timesheet_env

    ts = client.post(
        "/api/timesheets/daily",
        json={"work_date": work_day.isoformat()},
        headers=_auth(tokens["emp1"]),
    ).json()
    ts_id = ts["id"]

    # Exceeding 240m verified attendance fails
    excess = client.post(
        f"/api/timesheets/daily/{ts_id}/entries",
        json={
            "module_or_project": "Backend",
            "task_title": "Too long",
            "task_description": "Exceeds attendance.",
            "hours": 5,
            "minutes": 0,
        },
        headers=_auth(tokens["emp1"]),
    )
    assert excess.status_code == 400

    # Wrong entry date fails
    wrong_date = client.post(
        f"/api/timesheets/daily/{ts_id}/entries",
        json={
            "work_date": "2026-12-15",
            "module_or_project": "Backend",
            "task_title": "Wrong Date",
            "task_description": "Date mismatch.",
            "hours": 1,
            "minutes": 0,
        },
        headers=_auth(tokens["emp1"]),
    )
    assert wrong_date.status_code == 400

    # emp2 has no completed attendance -> cannot add entry
    ts2 = client.post(
        "/api/timesheets/daily",
        json={"work_date": work_day.isoformat()},
        headers=_auth(tokens["emp2"]),
    ).json()
    no_att = client.post(
        f"/api/timesheets/daily/{ts2['id']}/entries",
        json={
            "module_or_project": "Backend",
            "task_title": "No Attendance",
            "task_description": "Should fail.",
            "hours": 1,
            "minutes": 0,
        },
        headers=_auth(tokens["emp2"]),
    )
    assert no_att.status_code == 400


def test_ai_draft_generation_uses_real_learning_activity_and_never_fabricates_hours(timesheet_env, monkeypatch):
    client, TestSessionLocal, tokens, ids, work_day = timesheet_env
    monkeypatch.setattr("app.ai.llm.groq_client.GroqService.is_configured", lambda self: False)

    ts = client.post(
        "/api/timesheets/daily",
        json={"work_date": work_day.isoformat()},
        headers=_auth(tokens["emp1"]),
    ).json()
    ts_id = ts["id"]

    # Case 1: No learning/task records -> 0 fabricated entries, missing sources reported
    draft_empty = client.post(
        f"/api/timesheets/daily/{ts_id}/generate-draft",
        headers=_auth(tokens["emp1"]),
    )
    assert draft_empty.status_code == 200
    body_empty = draft_empty.json()
    assert body_empty["ai_provider_configured"] is False
    assert body_empty["added_entries_count"] == 0
    assert len(body_empty["missing_sources"]) >= 1

    # Case 2: Seed real LearningProgress on work_day (03:30 UTC = 09:00 IST on 2026-12-16)
    with TestSessionLocal() as db:
        mod = LearningModule(
            title="Onboarding Security",
            description="Security module",
            learning_objectives=["Learn security"],
            passing_score=70,
            is_published=True,
            is_public_to_all=True,
            created_by=ids["hr"],
        )
        db.add(mod)
        db.flush()
        db.add(
            LearningProgress(
                module_id=mod.id,
                employee_id=ids["emp1"],
                theory_completed=True,
                theory_completed_at=datetime(2026, 12, 16, 4, 0, tzinfo=timezone.utc),
            )
        )
        db.commit()

    draft_with_learning = client.post(
        f"/api/timesheets/daily/{ts_id}/generate-draft",
        headers=_auth(tokens["emp1"]),
    )
    assert draft_with_learning.status_code == 200
    body_learning = draft_with_learning.json()
    assert body_learning["added_entries_count"] == 1
    suggested = body_learning["timesheet"]["entries"][0]
    assert suggested["is_ai_suggested"] is True
    assert suggested["minutes_spent"] == 0  # Never fabricated!
    assert "Onboarding Security" in suggested["module_or_project"]


def test_submission_isolation_and_hr_approve_reject_workflow(timesheet_env):
    client, _, tokens, ids, work_day = timesheet_env

    ts = client.post(
        "/api/timesheets/daily",
        json={"work_date": work_day.isoformat()},
        headers=_auth(tokens["emp1"]),
    ).json()
    ts_id = ts["id"]

    # emp2 cannot access emp1's timesheet
    assert client.get(f"/api/timesheets/daily/{ts_id}", headers=_auth(tokens["emp2"])).status_code == 403

    # Add 2h entry (2h < 4h verified attendance)
    client.post(
        f"/api/timesheets/daily/{ts_id}/entries",
        json={
            "module_or_project": "Core Platform",
            "task_title": "Feature Work",
            "task_description": "Implemented feature.",
            "hours": 2,
            "minutes": 0,
        },
        headers=_auth(tokens["emp1"]),
    )

    # Submitting with unaccounted hours requires explicit confirmation
    unconfirmed = client.post(
        f"/api/timesheets/daily/{ts_id}/submit",
        json={"confirm_unaccounted_hours": False},
        headers=_auth(tokens["emp1"]),
    )
    assert unconfirmed.status_code == 400

    # Confirmed submit succeeds
    submitted = client.post(
        f"/api/timesheets/daily/{ts_id}/submit",
        json={"confirm_unaccounted_hours": True, "employee_comments": "Remaining 2h in meetings."},
        headers=_auth(tokens["emp1"]),
    )
    assert submitted.status_code == 200
    assert submitted.json()["status"] == "Submitted"

    # Submitted timesheet cannot be edited
    edit_blocked = client.post(
        f"/api/timesheets/daily/{ts_id}/entries",
        json={
            "module_or_project": "Core",
            "task_title": "Extra",
            "task_description": "Blocked.",
            "hours": 1,
            "minutes": 0,
        },
        headers=_auth(tokens["emp1"]),
    )
    assert edit_blocked.status_code == 400

    # Employee cannot access HR endpoints or approve/reject
    assert client.get("/api/timesheets/hr/daily", headers=_auth(tokens["emp1"])).status_code == 403
    assert (
        client.post(f"/api/timesheets/hr/daily/{ts_id}/approve", headers=_auth(tokens["emp1"])).status_code
        == 403
    )

    # HR reject requires mandatory feedback
    bad_reject = client.post(
        f"/api/timesheets/hr/daily/{ts_id}/reject",
        json={"hr_comments": ""},
        headers=_auth(tokens["hr"]),
    )
    assert bad_reject.status_code == 422

    # HR rejects with feedback
    rejected = client.post(
        f"/api/timesheets/hr/daily/{ts_id}/reject",
        json={"hr_comments": "Please detail the remaining 2 hours."},
        headers=_auth(tokens["hr"]),
    )
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "Rejected"

    # Employee can edit & resubmit after rejection
    add_after_reject = client.post(
        f"/api/timesheets/daily/{ts_id}/entries",
        json={
            "module_or_project": "Meetings",
            "task_title": "Sprint Sync",
            "task_description": "Team sync & review.",
            "hours": 2,
            "minutes": 0,
        },
        headers=_auth(tokens["emp1"]),
    )
    assert add_after_reject.status_code == 201
    assert add_after_reject.json()["total_minutes"] == 240
    assert add_after_reject.json()["unaccounted_minutes"] == 0

    resubmit = client.post(
        f"/api/timesheets/daily/{ts_id}/submit",
        json={"confirm_unaccounted_hours": False},
        headers=_auth(tokens["emp1"]),
    )
    assert resubmit.status_code == 200
    assert resubmit.json()["status"] == "Submitted"

    # HR approves
    approved = client.post(
        f"/api/timesheets/hr/daily/{ts_id}/approve",
        json={"hr_comments": "Looks good."},
        headers=_auth(tokens["hr"]),
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "Approved"

    # Weekly HR report reflects approved hours
    weekly = client.get(
        f"/api/timesheets/hr/reports/weekly?reference_date={work_day.isoformat()}",
        headers=_auth(tokens["hr"]),
    )
    assert weekly.status_code == 200
    emp1_row = next(e for e in weekly.json()["employees"] if e["employee_id"] == ids["emp1"])
    assert emp1_row["approved_count"] == 1
    assert emp1_row["total_task_minutes"] == 240
