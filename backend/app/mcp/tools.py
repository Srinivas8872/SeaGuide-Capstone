from datetime import date
import json

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.ai.timesheet.draft_generator import StructuredActivityDraftGenerator
from app.db import session as db_session
from app.mcp.auth import authenticate_mcp_user, authorize_roles
from app.mcp.schemas import (
    HRRequestAssistanceInput,
    OptionalDateInput,
    OptionalEmployeeInput,
    SearchKnowledgeInput,
)
from app.models.user import UserRole
from app.modules.attendance import service as attendance_service
from app.modules.learning import service as learning_service
from app.modules.timesheets import service as timesheets_service
from app.modules.timesheets.models import TimesheetStatus


def get_mcp_db() -> Session:
    """Return a database session for MCP tool execution (monkeypatchable in tests)."""
    return db_session.SessionLocal()


def _parse_date_or_today(work_date: str | None) -> date:
    if work_date:
        return date.fromisoformat(work_date)
    return attendance_service._local_work_date(attendance_service._utcnow())


def _dump(data: object) -> str:
    return json.dumps(data, default=str)


# --- Employee Read-Only Tools ---


def tool_search_knowledge(auth_token: str, query: str) -> str:
    SearchKnowledgeInput(query=query)
    db = get_mcp_db()
    try:
        user = authenticate_mcp_user(db, auth_token)
        # Reuse existing RAGPipeline (note: can be overridden via app.ai.router.get_rag_pipeline in app/tests)
        from app.ai.router import get_rag_pipeline

        result = get_rag_pipeline().ask(db, user, query)
        return _dump(
            {
                "answer": result.answer,
                "sufficient_context": result.sufficient_context,
                "used_fallback": result.used_fallback,
                "sources": [
                    {
                        "title": s.title,
                        "source_type": s.source_type,
                        "module_id": s.module_id,
                        "similarity": s.similarity,
                    }
                    for s in result.sources
                ],
            }
        )
    finally:
        db.close()


def tool_get_my_learning_progress(auth_token: str) -> str:
    db = get_mcp_db()
    try:
        user = authenticate_mcp_user(db, auth_token)
        overview = learning_service.get_employee_progress_overview(db, user)
        return _dump(overview.model_dump())
    finally:
        db.close()


def tool_list_my_pending_modules(auth_token: str) -> str:
    db = get_mcp_db()
    try:
        user = authenticate_mcp_user(db, auth_token)
        overview = learning_service.get_employee_progress_overview(db, user)
        pending = [m.model_dump() for m in overview.modules if not m.progress.is_completed]
        return _dump({"pending_count": len(pending), "pending_modules": pending})
    finally:
        db.close()


def tool_get_my_attendance_summary(auth_token: str) -> str:
    db = get_mcp_db()
    try:
        user = authenticate_mcp_user(db, auth_token)
        today = attendance_service.get_today_summary(db, user)
        weekly = attendance_service.get_weekly_summary(db, user.id)
        return _dump({"today": today.model_dump(), "weekly": weekly.model_dump()})
    finally:
        db.close()


def tool_get_my_daily_activities(auth_token: str, work_date: str | None = None) -> str:
    OptionalDateInput(work_date=work_date)
    db = get_mcp_db()
    try:
        user = authenticate_mcp_user(db, auth_token)
        target_date = _parse_date_or_today(work_date)
        result = StructuredActivityDraftGenerator().generate_daily_draft(db, user.id, target_date)
        return _dump(
            {
                "work_date": target_date.isoformat(),
                "available_sources": result.available_sources,
                "missing_sources": result.missing_sources,
                "notes": result.notes,
                "activities": [s.model_dump() for s in result.suggestions],
            }
        )
    finally:
        db.close()


def tool_get_my_timesheet_status(auth_token: str, work_date: str | None = None) -> str:
    OptionalDateInput(work_date=work_date)
    db = get_mcp_db()
    try:
        user = authenticate_mcp_user(db, auth_token)
        sheets = timesheets_service.list_employee_timesheets(db, user)
        if work_date:
            target = date.fromisoformat(work_date)
            sheets = [s for s in sheets if s.work_date == target]
        return _dump({"count": len(sheets), "timesheets": [s.model_dump() for s in sheets]})
    finally:
        db.close()


def tool_get_my_timesheet_draft(auth_token: str, work_date: str | None = None) -> str:
    OptionalDateInput(work_date=work_date)
    db = get_mcp_db()
    try:
        user = authenticate_mcp_user(db, auth_token)
        target_date = _parse_date_or_today(work_date)
        sheets = timesheets_service.list_employee_timesheets(db, user)
        existing = next((s for s in sheets if s.work_date == target_date), None)
        if existing is not None:
            return _dump({"mode": "existing_timesheet", "timesheet": existing.model_dump()})
        preview = StructuredActivityDraftGenerator().generate_daily_draft(db, user.id, target_date)
        return _dump(
            {
                "mode": "preview_only",
                "work_date": target_date.isoformat(),
                "notes": preview.notes,
                "suggestions": [s.model_dump() for s in preview.suggestions],
            }
        )
    finally:
        db.close()


def tool_request_hr_assistance(
    auth_token: str, topic: str, details: str, confirmed: bool = False
) -> str:
    validated = HRRequestAssistanceInput(topic=topic, details=details, confirmed=confirmed)
    db = get_mcp_db()
    try:
        user = authenticate_mcp_user(db, auth_token)
        if not validated.confirmed:
            return _dump(
                {
                    "status": "confirmation_required",
                    "message": (
                        f"Please confirm submitting an HR assistance request on '{validated.topic}'."
                    ),
                }
            )
        return _dump(
            {
                "status": "submitted",
                "employee_id": user.id,
                "employee_name": user.full_name,
                "topic": validated.topic,
                "details": validated.details,
                "message": "Your HR assistance request has been logged for HR follow-up.",
            }
        )
    finally:
        db.close()


# --- HR & Admin Role-Protected Tools ---


def tool_get_employee_learning_report(auth_token: str, employee_id: int | None = None) -> str:
    OptionalEmployeeInput(employee_id=employee_id)
    db = get_mcp_db()
    try:
        user = authenticate_mcp_user(db, auth_token)
        authorize_roles(user, (UserRole.HR, UserRole.ADMIN))
        if employee_id is not None:
            perf = learning_service.get_hr_employee_results(db, employee_id)
            return _dump(perf.model_dump())
        reports = learning_service.get_hr_reports(db)
        return _dump({"reports": [r.model_dump() for r in reports]})
    finally:
        db.close()


def tool_get_employee_attendance_summary(auth_token: str, employee_id: int | None = None) -> str:
    OptionalEmployeeInput(employee_id=employee_id)
    db = get_mcp_db()
    try:
        user = authenticate_mcp_user(db, auth_token)
        authorize_roles(user, (UserRole.HR, UserRole.ADMIN))
        if employee_id is not None:
            hist = attendance_service.get_hr_employee_history(db, employee_id)
            return _dump(hist.model_dump())
        report = attendance_service.get_hr_attendance_reports(db)
        return _dump(report.model_dump())
    finally:
        db.close()


def tool_get_employee_timesheet_status(
    auth_token: str, employee_id: int | None = None, work_date: str | None = None
) -> str:
    OptionalEmployeeInput(employee_id=employee_id)
    OptionalDateInput(work_date=work_date)
    db = get_mcp_db()
    try:
        user = authenticate_mcp_user(db, auth_token)
        authorize_roles(user, (UserRole.HR, UserRole.ADMIN))
        target_date = date.fromisoformat(work_date) if work_date else None
        sheets = timesheets_service.list_hr_daily_timesheets(
            db, employee_id=employee_id, work_date=target_date
        )
        return _dump({"count": len(sheets), "timesheets": [s.model_dump() for s in sheets]})
    finally:
        db.close()


def tool_get_pending_timesheet_reviews(auth_token: str) -> str:
    db = get_mcp_db()
    try:
        user = authenticate_mcp_user(db, auth_token)
        authorize_roles(user, (UserRole.HR, UserRole.ADMIN))
        pending = timesheets_service.list_hr_daily_timesheets(
            db, status_filter=TimesheetStatus.SUBMITTED
        )
        return _dump({"pending_count": len(pending), "timesheets": [s.model_dump() for s in pending]})
    finally:
        db.close()
