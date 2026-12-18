import asyncio
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import pytest
from sqlalchemy.orm import Session, sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.security import create_access_token, hash_password  # noqa: E402
from app.db.init_db import init_db  # noqa: E402
from app.db.session import create_db_engine  # noqa: E402
from app.mcp.server import call_mcp_tool, discover_mcp_tools  # noqa: E402
from app.models.user import User, UserRole  # noqa: E402
from app.modules.attendance.models import WorkSession, WorkSessionStatus  # noqa: E402
from app.modules.learning.models import LearningModule, ModuleAssignment  # noqa: E402


@pytest.fixture()
def mcp_env(monkeypatch, tmp_path: Path):
    db_file = tmp_path / "test_mcp.db"
    test_engine = create_db_engine(f"sqlite:///{db_file.as_posix()}")
    TestSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine,
        class_=Session,
    )
    init_db(target_engine=test_engine)

    monkeypatch.setattr("app.mcp.tools.get_mcp_db", lambda: TestSessionLocal())

    with TestSessionLocal() as db:
        hr_user = User(
            full_name="HR Manager",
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
        db.add_all([hr_user, emp1])
        db.commit()
        db.refresh(hr_user)
        db.refresh(emp1)

        mod = LearningModule(
            title="MCP Onboarding",
            description="MCP module",
            learning_objectives=["Learn MCP"],
            passing_score=70,
            is_published=True,
            is_public_to_all=False,
            created_by=hr_user.id,
        )
        db.add(mod)
        db.flush()
        db.add(ModuleAssignment(module_id=mod.id, employee_id=emp1.id, assigned_by=hr_user.id))
        db.add(
            WorkSession(
                employee_id=emp1.id,
                work_date=date.today(),
                start_time=datetime.now(timezone.utc),
                end_time=datetime.now(timezone.utc),
                total_duration_seconds=3600,
                total_break_seconds=0,
                actual_work_seconds=3600,
                status=WorkSessionStatus.COMPLETED,
            )
        )
        db.commit()

        tokens = {
            "hr": create_access_token(str(hr_user.id), hr_user.role.value),
            "emp1": create_access_token(str(emp1.id), emp1.role.value),
        }
        ids = {"hr": hr_user.id, "emp1": emp1.id}

    try:
        yield tokens, ids
    finally:
        test_engine.dispose()


def test_mcp_server_client_tool_discovery_and_execution(mcp_env):
    tokens, ids = mcp_env

    # Actual FastMCP Client <-> Server tool discovery
    discovered = asyncio.run(discover_mcp_tools())
    names = {t["name"] for t in discovered}
    assert "get_my_learning_progress" in names
    assert "get_my_attendance_summary" in names
    assert "get_employee_learning_report" in names
    assert len(names) == 12

    # Employee calls read-only learning progress via MCP Client
    progress = asyncio.run(
        call_mcp_tool("get_my_learning_progress", {"auth_token": tokens["emp1"]})
    )
    assert progress["total_modules"] == 1
    assert progress["pending_modules"] == 1

    # Employee calls attendance summary via MCP Client
    att = asyncio.run(
        call_mcp_tool("get_my_attendance_summary", {"auth_token": tokens["emp1"]})
    )
    assert att["today"]["actual_work_seconds"] == 3600

    # Employee cannot call HR tool via MCP
    with pytest.raises(Exception):
        asyncio.run(
            call_mcp_tool("get_employee_learning_report", {"auth_token": tokens["emp1"]})
        )

    # HR can call HR tool via MCP
    hr_report = asyncio.run(
        call_mcp_tool(
            "get_employee_learning_report",
            {"auth_token": tokens["hr"], "employee_id": ids["emp1"]},
        )
    )
    assert hr_report["employee"]["id"] == ids["emp1"]

    # Invalid arguments rejected
    with pytest.raises(Exception):
        asyncio.run(
            call_mcp_tool("get_my_timesheet_status", {"auth_token": tokens["emp1"], "work_date": "bad-date"})
        )

    # Sensitive tool requires confirmation
    unconfirmed = asyncio.run(
        call_mcp_tool(
            "request_hr_assistance",
            {"auth_token": tokens["emp1"], "topic": "Payroll", "details": "Need tax form", "confirmed": False},
        )
    )
    assert unconfirmed["status"] == "confirmation_required"

    confirmed = asyncio.run(
        call_mcp_tool(
            "request_hr_assistance",
            {"auth_token": tokens["emp1"], "topic": "Payroll", "details": "Need tax form", "confirmed": True},
        )
    )
    assert confirmed["status"] == "submitted"
