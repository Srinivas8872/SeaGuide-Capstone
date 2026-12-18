from datetime import date, datetime, timedelta, timezone, tzinfo
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.models.user import User, UserRole
from app.modules.attendance.models import WorkBreak, WorkSession, WorkSessionStatus
from app.modules.attendance.schemas import (
    AttendanceStatusResponse,
    DailyBreakdownItem,
    HRAttendanceReportResponse,
    HREmployeeAttendanceHistoryResponse,
    HREmployeeAttendanceSummary,
    TodayAttendanceSummaryResponse,
    WeeklySummaryResponse,
    WorkBreakResponse,
    WorkSessionResponse,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _get_display_tz() -> tzinfo:
    settings = get_settings()
    try:
        return ZoneInfo(settings.display_timezone)
    except ZoneInfoNotFoundError:
        if settings.display_timezone == "Asia/Kolkata":
            return timezone(timedelta(hours=5, minutes=30))
        return timezone.utc


def _local_work_date(utc_dt: datetime) -> date:
    return _ensure_utc(utc_dt).astimezone(_get_display_tz()).date()


def _serialize_break(brk: WorkBreak) -> WorkBreakResponse:
    return WorkBreakResponse(
        id=brk.id,
        work_session_id=brk.work_session_id,
        start_time=_ensure_utc(brk.start_time),
        end_time=_ensure_utc(brk.end_time) if brk.end_time else None,
        duration_seconds=brk.duration_seconds,
    )


def _serialize_session(session: WorkSession) -> WorkSessionResponse:
    return WorkSessionResponse(
        id=session.id,
        employee_id=session.employee_id,
        work_date=session.work_date,
        start_time=_ensure_utc(session.start_time),
        end_time=_ensure_utc(session.end_time) if session.end_time else None,
        total_duration_seconds=session.total_duration_seconds,
        total_break_seconds=session.total_break_seconds,
        actual_work_seconds=session.actual_work_seconds,
        status=session.status,
        breaks=[_serialize_break(b) for b in session.breaks],
    )


def _get_active_session(db: Session, employee_id: int) -> WorkSession | None:
    stmt = (
        select(WorkSession)
        .options(selectinload(WorkSession.breaks))
        .where(
            WorkSession.employee_id == employee_id,
            WorkSession.status == WorkSessionStatus.IN_PROGRESS,
        )
        .order_by(WorkSession.start_time.desc())
    )
    return db.execute(stmt).scalar_one_or_none()


def _get_active_break(session: WorkSession | None) -> WorkBreak | None:
    if session is None:
        return None
    for brk in session.breaks:
        if brk.end_time is None:
            return brk
    return None


def start_work(db: Session, employee: User) -> WorkSessionResponse:
    existing = _get_active_session(db, employee.id)
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An active work session is already in progress.",
        )

    now = _utcnow()
    session = WorkSession(
        employee_id=employee.id,
        work_date=_local_work_date(now),
        start_time=now,
        status=WorkSessionStatus.IN_PROGRESS,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    # Reload with breaks relationship initialized
    created = db.execute(
        select(WorkSession)
        .options(selectinload(WorkSession.breaks))
        .where(WorkSession.id == session.id)
    ).scalar_one()
    return _serialize_session(created)


def start_break(db: Session, employee: User) -> WorkBreakResponse:
    session = _get_active_session(db, employee.id)
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No active work session found. Please start work first.",
        )

    if _get_active_break(session) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A break is already active.",
        )

    now = _utcnow()
    brk = WorkBreak(work_session_id=session.id, start_time=now)
    db.add(brk)
    db.commit()
    db.refresh(brk)
    return _serialize_break(brk)


def end_break(db: Session, employee: User) -> WorkBreakResponse:
    session = _get_active_session(db, employee.id)
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No active work session found.",
        )

    active_break = _get_active_break(session)
    if active_break is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No active break found to end.",
        )

    now = _utcnow()
    duration = max(0, int((now - _ensure_utc(active_break.start_time)).total_seconds()))
    active_break.end_time = now
    active_break.duration_seconds = duration

    session.total_break_seconds = sum(max(0, b.duration_seconds) for b in session.breaks)
    db.commit()
    db.refresh(active_break)
    return _serialize_break(active_break)


def end_work(db: Session, employee: User) -> WorkSessionResponse:
    session = _get_active_session(db, employee.id)
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No active work session found.",
        )

    if _get_active_break(session) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot end work while a break is active. Please end your break first.",
        )

    now = _utcnow()
    total_duration = max(0, int((now - _ensure_utc(session.start_time)).total_seconds()))
    total_break = sum(max(0, b.duration_seconds) for b in session.breaks)
    actual_work = max(0, total_duration - total_break)

    session.end_time = now
    session.total_duration_seconds = total_duration
    session.total_break_seconds = total_break
    session.actual_work_seconds = actual_work
    session.status = WorkSessionStatus.COMPLETED

    db.commit()
    db.refresh(session)
    return _serialize_session(session)


def _compute_employee_state(db: Session, employee_id: int, today: date) -> tuple[str, WorkSession | None, WorkBreak | None, WorkSession | None]:
    active_session = _get_active_session(db, employee_id)
    active_break = _get_active_break(active_session)

    latest_today = db.execute(
        select(WorkSession)
        .options(selectinload(WorkSession.breaks))
        .where(
            WorkSession.employee_id == employee_id,
            WorkSession.work_date == today,
        )
        .order_by(WorkSession.start_time.desc())
    ).scalars().first()

    if active_session is not None:
        state = "on_break" if active_break is not None else "working"
    elif latest_today is not None and latest_today.status == WorkSessionStatus.COMPLETED:
        state = "completed"
    else:
        state = "not_started"

    return state, active_session, active_break, latest_today


def get_status(db: Session, employee: User) -> AttendanceStatusResponse:
    today = _local_work_date(_utcnow())
    state, active_session, active_break, latest_today = _compute_employee_state(
        db, employee.id, today
    )
    return AttendanceStatusResponse(
        state=state,
        active_session=_serialize_session(active_session) if active_session else None,
        active_break=_serialize_break(active_break) if active_break else None,
        latest_today_session=_serialize_session(latest_today) if latest_today else None,
    )


def get_today_summary(db: Session, employee: User) -> TodayAttendanceSummaryResponse:
    settings = get_settings()
    today = _local_work_date(_utcnow())
    state, _, _, _ = _compute_employee_state(db, employee.id, today)

    sessions = db.execute(
        select(WorkSession)
        .options(selectinload(WorkSession.breaks))
        .where(
            WorkSession.employee_id == employee.id,
            WorkSession.work_date == today,
        )
        .order_by(WorkSession.start_time.asc())
    ).scalars().all()

    return TodayAttendanceSummaryResponse(
        work_date=today,
        state=state,
        sessions_count=len(sessions),
        total_duration_seconds=sum(s.total_duration_seconds for s in sessions),
        total_break_seconds=sum(s.total_break_seconds for s in sessions),
        actual_work_seconds=sum(s.actual_work_seconds for s in sessions),
        daily_target_seconds=int(settings.daily_work_target_hours * 3600),
        sessions=[_serialize_session(s) for s in sessions],
    )


def get_history(db: Session, employee_id: int) -> list[WorkSessionResponse]:
    sessions = db.execute(
        select(WorkSession)
        .options(selectinload(WorkSession.breaks))
        .where(WorkSession.employee_id == employee_id)
        .order_by(WorkSession.start_time.desc())
    ).scalars().all()
    return [_serialize_session(s) for s in sessions]


def get_weekly_summary(db: Session, employee_id: int) -> WeeklySummaryResponse:
    settings = get_settings()
    today = _local_work_date(_utcnow())
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=6)

    sessions = db.execute(
        select(WorkSession)
        .where(
            WorkSession.employee_id == employee_id,
            WorkSession.work_date >= week_start,
            WorkSession.work_date <= week_end,
        )
        .order_by(WorkSession.work_date.asc())
    ).scalars().all()

    by_day: dict[date, list[WorkSession]] = {}
    for s in sessions:
        by_day.setdefault(s.work_date, []).append(s)

    days: list[DailyBreakdownItem] = []
    for offset in range(7):
        day_date = week_start + timedelta(days=offset)
        day_name = day_date.strftime("%A")
        day_sessions = by_day.get(day_date, [])
        days.append(
            DailyBreakdownItem(
                work_date=day_date,
                day_name=day_name,
                is_working_day=day_name in settings.working_days,
                total_duration_seconds=sum(s.total_duration_seconds for s in day_sessions),
                total_break_seconds=sum(s.total_break_seconds for s in day_sessions),
                actual_work_seconds=sum(s.actual_work_seconds for s in day_sessions),
                sessions_count=len(day_sessions),
            )
        )

    return WeeklySummaryResponse(
        week_start=week_start,
        week_end=week_end,
        working_days=settings.working_days,
        weekly_target_seconds=int(settings.weekly_work_target_hours * 3600),
        total_duration_seconds=sum(d.total_duration_seconds for d in days),
        total_break_seconds=sum(d.total_break_seconds for d in days),
        actual_work_seconds=sum(d.actual_work_seconds for d in days),
        days=days,
    )


def _get_employee_or_404(db: Session, employee_id: int) -> User:
    employee = db.execute(
        select(User).where(User.id == employee_id, User.role == UserRole.EMPLOYEE)
    ).scalar_one_or_none()
    if employee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee not found.",
        )
    return employee


def _build_hr_employee_summaries(db: Session) -> tuple[date, list[HREmployeeAttendanceSummary]]:
    today = _local_work_date(_utcnow())
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=6)

    employees = db.execute(
        select(User).where(User.role == UserRole.EMPLOYEE).order_by(User.full_name.asc())
    ).scalars().all()

    summaries: list[HREmployeeAttendanceSummary] = []
    for emp in employees:
        state, _, _, _ = _compute_employee_state(db, emp.id, today)
        all_sessions = db.execute(
            select(WorkSession).where(WorkSession.employee_id == emp.id)
        ).scalars().all()

        today_work = sum(s.actual_work_seconds for s in all_sessions if s.work_date == today)
        today_break = sum(s.total_break_seconds for s in all_sessions if s.work_date == today)
        weekly_work = sum(
            s.actual_work_seconds for s in all_sessions if week_start <= s.work_date <= week_end
        )
        completed_count = sum(1 for s in all_sessions if s.status == WorkSessionStatus.COMPLETED)

        summaries.append(
            HREmployeeAttendanceSummary(
                employee_id=emp.id,
                full_name=emp.full_name,
                email=emp.email,
                is_active=emp.is_active,
                current_state=state,
                today_actual_work_seconds=today_work,
                today_break_seconds=today_break,
                weekly_actual_work_seconds=weekly_work,
                completed_sessions_count=completed_count,
            )
        )
    return today, summaries


def get_hr_employees_attendance(db: Session) -> list[HREmployeeAttendanceSummary]:
    _, summaries = _build_hr_employee_summaries(db)
    return summaries


def get_hr_employee_history(db: Session, employee_id: int) -> HREmployeeAttendanceHistoryResponse:
    employee = _get_employee_or_404(db, employee_id)
    today = _local_work_date(_utcnow())
    state, _, _, _ = _compute_employee_state(db, employee.id, today)
    return HREmployeeAttendanceHistoryResponse(
        employee_id=employee.id,
        full_name=employee.full_name,
        email=employee.email,
        current_state=state,
        weekly_summary=get_weekly_summary(db, employee.id),
        sessions=get_history(db, employee.id),
    )


def get_hr_attendance_reports(db: Session) -> HRAttendanceReportResponse:
    settings = get_settings()
    today, summaries = _build_hr_employee_summaries(db)
    return HRAttendanceReportResponse(
        work_date=today,
        total_employees=len(summaries),
        currently_working_count=sum(1 for e in summaries if e.current_state == "working"),
        currently_on_break_count=sum(1 for e in summaries if e.current_state == "on_break"),
        completed_today_count=sum(1 for e in summaries if e.current_state == "completed"),
        daily_target_seconds=int(settings.daily_work_target_hours * 3600),
        weekly_target_seconds=int(settings.weekly_work_target_hours * 3600),
        employees=summaries,
    )
