from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.ai.timesheet.draft_generator import (
    StructuredActivityDraftGenerator,
    TimesheetDraftGenerator,
)
from app.models.user import User, UserRole
from app.modules.attendance.models import WorkSession, WorkSessionStatus
from app.modules.attendance.service import _local_work_date
from app.modules.timesheets.models import DailyTimesheet, TimesheetEntry, TimesheetStatus
from app.modules.timesheets.schemas import (
    AIDraftGenerationResponse,
    DailyTimesheetCreateRequest,
    DailyTimesheetResponse,
    DailyTimesheetSubmitRequest,
    DailyTimesheetSummaryResponse,
    HRApproveTimesheetRequest,
    HRRejectTimesheetRequest,
    HRWeeklyTimesheetEmployeeSummary,
    HRWeeklyTimesheetReportResponse,
    TimesheetEntryCreateRequest,
    TimesheetEntryResponse,
    TimesheetEntryUpdateRequest,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _minutes_to_decimal_hours(minutes: int) -> Decimal:
    return (Decimal(minutes) / Decimal(60)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _get_verified_attendance_minutes(db: Session, employee_id: int, work_date: date) -> int:
    """Compute verified working minutes strictly from completed Phase 5B WorkSession records."""
    sessions = db.execute(
        select(WorkSession).where(
            WorkSession.employee_id == employee_id,
            WorkSession.work_date == work_date,
            WorkSession.status == WorkSessionStatus.COMPLETED,
        )
    ).scalars().all()
    total_seconds = sum(max(0, s.actual_work_seconds) for s in sessions)
    return total_seconds // 60


def _recalculate_timesheet_total(timesheet: DailyTimesheet) -> int:
    total = sum(max(0, e.minutes_spent) for e in timesheet.entries)
    timesheet.total_minutes = total
    return total


def _serialize_entry(entry: TimesheetEntry) -> TimesheetEntryResponse:
    mins = max(0, entry.minutes_spent)
    return TimesheetEntryResponse(
        id=entry.id,
        timesheet_id=entry.timesheet_id,
        work_date=entry.work_date,
        module_or_project=entry.module_or_project,
        task_title=entry.task_title,
        task_description=entry.task_description,
        minutes_spent=mins,
        hours_part=mins // 60,
        minutes_part=mins % 60,
        total_hours_decimal=_minutes_to_decimal_hours(mins),
        is_ai_suggested=entry.is_ai_suggested,
        created_at=entry.created_at,
        updated_at=entry.updated_at,
    )


def _serialize_timesheet(db: Session, timesheet: DailyTimesheet, employee: User) -> DailyTimesheetResponse:
    verified_minutes = _get_verified_attendance_minutes(db, timesheet.employee_id, timesheet.work_date)
    total_minutes = _recalculate_timesheet_total(timesheet)
    unaccounted = max(0, verified_minutes - total_minutes)
    return DailyTimesheetResponse(
        id=timesheet.id,
        employee_id=timesheet.employee_id,
        employee_name=employee.full_name,
        employee_email=employee.email,
        work_date=timesheet.work_date,
        total_minutes=total_minutes,
        total_hours_decimal=_minutes_to_decimal_hours(total_minutes),
        verified_attendance_minutes=verified_minutes,
        verified_attendance_hours_decimal=_minutes_to_decimal_hours(verified_minutes),
        unaccounted_minutes=unaccounted,
        status=timesheet.status,
        employee_comments=timesheet.employee_comments,
        hr_comments=timesheet.hr_comments,
        submitted_at=timesheet.submitted_at,
        reviewed_at=timesheet.reviewed_at,
        reviewed_by=timesheet.reviewed_by,
        created_at=timesheet.created_at,
        updated_at=timesheet.updated_at,
        entries=[_serialize_entry(e) for e in timesheet.entries],
    )


def _get_timesheet_or_404(db: Session, timesheet_id: int) -> DailyTimesheet:
    ts = db.execute(
        select(DailyTimesheet)
        .options(selectinload(DailyTimesheet.entries))
        .where(DailyTimesheet.id == timesheet_id)
    ).scalar_one_or_none()
    if ts is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Daily timesheet not found.",
        )
    return ts


def _get_employee_timesheet_or_403(
    db: Session, timesheet_id: int, employee_id: int
) -> DailyTimesheet:
    ts = _get_timesheet_or_404(db, timesheet_id)
    if ts.employee_id != employee_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this timesheet.",
        )
    return ts


def _ensure_editable(ts: DailyTimesheet) -> None:
    if ts.status not in (TimesheetStatus.DRAFT, TimesheetStatus.REJECTED):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Timesheet in '{ts.status.value}' status cannot be modified.",
        )


def create_daily_timesheet(
    db: Session, employee: User, payload: DailyTimesheetCreateRequest
) -> DailyTimesheetResponse:
    existing = db.execute(
        select(DailyTimesheet).where(
            DailyTimesheet.employee_id == employee.id,
            DailyTimesheet.work_date == payload.work_date,
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A daily timesheet already exists for {payload.work_date}.",
        )

    ts = DailyTimesheet(
        employee_id=employee.id,
        work_date=payload.work_date,
        employee_comments=payload.employee_comments,
        status=TimesheetStatus.DRAFT,
    )
    db.add(ts)
    db.commit()
    return _serialize_timesheet(db, _get_timesheet_or_404(db, ts.id), employee)


def list_employee_timesheets(db: Session, employee: User) -> list[DailyTimesheetResponse]:
    rows = db.execute(
        select(DailyTimesheet)
        .options(selectinload(DailyTimesheet.entries))
        .where(DailyTimesheet.employee_id == employee.id)
        .order_by(DailyTimesheet.work_date.desc())
    ).scalars().all()
    return [_serialize_timesheet(db, ts, employee) for ts in rows]


def get_employee_timesheet(
    db: Session, timesheet_id: int, employee: User
) -> DailyTimesheetResponse:
    ts = _get_employee_timesheet_or_403(db, timesheet_id, employee.id)
    return _serialize_timesheet(db, ts, employee)


def add_entry(
    db: Session,
    timesheet_id: int,
    employee: User,
    payload: TimesheetEntryCreateRequest,
) -> DailyTimesheetResponse:
    ts = _get_employee_timesheet_or_403(db, timesheet_id, employee.id)
    _ensure_editable(ts)

    entry_date = payload.work_date or ts.work_date
    if entry_date != ts.work_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Entry work_date ({entry_date}) must match timesheet date ({ts.work_date}).",
        )

    entry_minutes = payload.hours * 60 + payload.minutes
    verified_minutes = _get_verified_attendance_minutes(db, employee.id, ts.work_date)
    if verified_minutes <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"No completed attendance hours recorded for {ts.work_date}.",
        )

    current_total = sum(e.minutes_spent for e in ts.entries)
    if current_total + entry_minutes > verified_minutes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Total task time ({current_total + entry_minutes}m) cannot exceed "
                f"verified attendance time ({verified_minutes}m)."
            ),
        )

    entry = TimesheetEntry(
        timesheet_id=ts.id,
        work_date=ts.work_date,
        module_or_project=payload.module_or_project.strip(),
        task_title=payload.task_title.strip(),
        task_description=payload.task_description.strip(),
        minutes_spent=entry_minutes,
        is_ai_suggested=False,
    )
    db.add(entry)
    ts.entries.append(entry)
    _recalculate_timesheet_total(ts)
    db.commit()
    return _serialize_timesheet(db, _get_timesheet_or_404(db, ts.id), employee)


def update_entry(
    db: Session,
    timesheet_id: int,
    entry_id: int,
    employee: User,
    payload: TimesheetEntryUpdateRequest,
) -> DailyTimesheetResponse:
    ts = _get_employee_timesheet_or_403(db, timesheet_id, employee.id)
    _ensure_editable(ts)

    entry = next((e for e in ts.entries if e.id == entry_id), None)
    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Timesheet entry not found.",
        )

    if payload.module_or_project is not None:
        entry.module_or_project = payload.module_or_project.strip()
    if payload.task_title is not None:
        entry.task_title = payload.task_title.strip()
    if payload.task_description is not None:
        entry.task_description = payload.task_description.strip()

    if payload.hours is not None or payload.minutes is not None:
        new_hours = payload.hours if payload.hours is not None else (entry.minutes_spent // 60)
        new_mins = payload.minutes if payload.minutes is not None else (entry.minutes_spent % 60)
        new_total_entry = new_hours * 60 + new_mins
        if new_total_entry <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Time spent must be greater than 0 minutes.",
            )
        verified_minutes = _get_verified_attendance_minutes(db, employee.id, ts.work_date)
        other_minutes = sum(e.minutes_spent for e in ts.entries if e.id != entry.id)
        if other_minutes + new_total_entry > verified_minutes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Total task time ({other_minutes + new_total_entry}m) cannot exceed "
                    f"verified attendance time ({verified_minutes}m)."
                ),
            )
        entry.minutes_spent = new_total_entry

    _recalculate_timesheet_total(ts)
    db.commit()
    return _serialize_timesheet(db, _get_timesheet_or_404(db, ts.id), employee)


def delete_entry(
    db: Session, timesheet_id: int, entry_id: int, employee: User
) -> DailyTimesheetResponse:
    ts = _get_employee_timesheet_or_403(db, timesheet_id, employee.id)
    _ensure_editable(ts)

    entry = next((e for e in ts.entries if e.id == entry_id), None)
    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Timesheet entry not found.",
        )

    db.delete(entry)
    ts.entries = [e for e in ts.entries if e.id != entry_id]
    _recalculate_timesheet_total(ts)
    db.commit()
    return _serialize_timesheet(db, _get_timesheet_or_404(db, ts.id), employee)


def get_summary(
    db: Session, timesheet_id: int, employee: User
) -> DailyTimesheetSummaryResponse:
    ts = _get_employee_timesheet_or_403(db, timesheet_id, employee.id)
    verified_minutes = _get_verified_attendance_minutes(db, employee.id, ts.work_date)
    total_minutes = _recalculate_timesheet_total(ts)
    unaccounted = max(0, verified_minutes - total_minutes)
    warning = (
        f"You have {unaccounted} unaccounted minute(s) compared to verified attendance."
        if unaccounted > 0
        else None
    )
    return DailyTimesheetSummaryResponse(
        timesheet_id=ts.id,
        work_date=ts.work_date,
        status=ts.status,
        verified_attendance_minutes=verified_minutes,
        verified_attendance_hours_decimal=_minutes_to_decimal_hours(verified_minutes),
        total_task_minutes=total_minutes,
        total_task_hours_decimal=_minutes_to_decimal_hours(total_minutes),
        unaccounted_minutes=unaccounted,
        has_unaccounted_hours=unaccounted > 0,
        unaccounted_warning=warning,
        has_attendance_record=verified_minutes > 0,
    )


def generate_daily_draft(
    db: Session,
    timesheet_id: int,
    employee: User,
    generator: TimesheetDraftGenerator | None = None,
) -> AIDraftGenerationResponse:
    ts = _get_employee_timesheet_or_403(db, timesheet_id, employee.id)
    _ensure_editable(ts)

    active_generator = generator or StructuredActivityDraftGenerator()
    result = active_generator.generate_daily_draft(db, employee.id, ts.work_date)

    existing_keys = {
        (e.module_or_project, e.task_title)
        for e in ts.entries
        if e.is_ai_suggested
    }
    added_count = 0
    for item in result.suggestions:
        key = (item.module_or_project, item.task_title)
        if key in existing_keys:
            continue
        entry = TimesheetEntry(
            timesheet_id=ts.id,
            work_date=ts.work_date,
            module_or_project=item.module_or_project,
            task_title=item.task_title,
            task_description=item.task_description,
            minutes_spent=0,  # Never fabricate task durations
            is_ai_suggested=True,
        )
        db.add(entry)
        added_count += 1

    if added_count > 0:
        db.commit()

    updated_ts = _serialize_timesheet(db, _get_timesheet_or_404(db, ts.id), employee)
    return AIDraftGenerationResponse(
        timesheet_id=ts.id,
        work_date=ts.work_date,
        ai_provider_configured=result.ai_provider_configured,
        generator_mode=result.generator_mode,
        available_sources=result.available_sources,
        missing_sources=result.missing_sources,
        notes=result.notes,
        added_entries_count=added_count,
        suggestions=result.suggestions,
        timesheet=updated_ts,
    )


def submit_timesheet(
    db: Session,
    timesheet_id: int,
    employee: User,
    payload: DailyTimesheetSubmitRequest,
) -> DailyTimesheetResponse:
    ts = _get_employee_timesheet_or_403(db, timesheet_id, employee.id)
    _ensure_editable(ts)

    if not ts.entries:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Add at least one work entry before submitting.",
        )

    if any(e.minutes_spent <= 0 for e in ts.entries):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="All entries must have time spent greater than 0 minutes before submitting.",
        )

    verified_minutes = _get_verified_attendance_minutes(db, employee.id, ts.work_date)
    if verified_minutes <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot submit timesheet without completed attendance hours for this date.",
        )

    total_minutes = _recalculate_timesheet_total(ts)
    if total_minutes > verified_minutes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Total task hours exceed verified attendance hours.",
        )

    unaccounted = verified_minutes - total_minutes
    if unaccounted > 0 and not payload.confirm_unaccounted_hours:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"{unaccounted} minute(s) of verified attendance are unaccounted for. "
                "Please confirm submission or add remaining entries."
            ),
        )

    if payload.employee_comments is not None:
        ts.employee_comments = payload.employee_comments.strip() or None

    ts.status = TimesheetStatus.SUBMITTED
    ts.submitted_at = _utcnow()
    db.commit()
    return _serialize_timesheet(db, _get_timesheet_or_404(db, ts.id), employee)


# --- HR / Admin Services ---


def list_hr_daily_timesheets(
    db: Session,
    employee_id: int | None = None,
    work_date: date | None = None,
    status_filter: TimesheetStatus | None = None,
) -> list[DailyTimesheetResponse]:
    stmt = (
        select(DailyTimesheet, User)
        .join(User, DailyTimesheet.employee_id == User.id)
        .options(selectinload(DailyTimesheet.entries))
        .order_by(DailyTimesheet.work_date.desc(), DailyTimesheet.id.desc())
    )
    if employee_id is not None:
        stmt = stmt.where(DailyTimesheet.employee_id == employee_id)
    if work_date is not None:
        stmt = stmt.where(DailyTimesheet.work_date == work_date)
    if status_filter is not None:
        stmt = stmt.where(DailyTimesheet.status == status_filter)

    rows = db.execute(stmt).all()
    return [_serialize_timesheet(db, ts, emp) for ts, emp in rows]


def get_hr_daily_timesheet(db: Session, timesheet_id: int) -> DailyTimesheetResponse:
    ts = _get_timesheet_or_404(db, timesheet_id)
    emp = db.get(User, ts.employee_id)
    if emp is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found.")
    return _serialize_timesheet(db, ts, emp)


def approve_timesheet(
    db: Session, timesheet_id: int, reviewer: User, payload: HRApproveTimesheetRequest
) -> DailyTimesheetResponse:
    ts = _get_timesheet_or_404(db, timesheet_id)
    if ts.status != TimesheetStatus.SUBMITTED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only Submitted timesheets can be approved.",
        )

    ts.status = TimesheetStatus.APPROVED
    ts.reviewed_at = _utcnow()
    ts.reviewed_by = reviewer.id
    if payload.hr_comments is not None:
        ts.hr_comments = payload.hr_comments.strip() or None
    db.commit()

    emp = db.get(User, ts.employee_id)
    return _serialize_timesheet(db, _get_timesheet_or_404(db, ts.id), emp)


def reject_timesheet(
    db: Session, timesheet_id: int, reviewer: User, payload: HRRejectTimesheetRequest
) -> DailyTimesheetResponse:
    ts = _get_timesheet_or_404(db, timesheet_id)
    if ts.status != TimesheetStatus.SUBMITTED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only Submitted timesheets can be rejected.",
        )

    feedback = payload.hr_comments.strip()
    if len(feedback) < 3:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Feedback is mandatory when rejecting a timesheet.",
        )

    ts.status = TimesheetStatus.REJECTED
    ts.reviewed_at = _utcnow()
    ts.reviewed_by = reviewer.id
    ts.hr_comments = feedback
    db.commit()

    emp = db.get(User, ts.employee_id)
    return _serialize_timesheet(db, _get_timesheet_or_404(db, ts.id), emp)


def get_hr_weekly_report(
    db: Session, reference_date: date | None = None
) -> HRWeeklyTimesheetReportResponse:
    target = reference_date or _local_work_date(_utcnow())
    week_start = target - timedelta(days=target.weekday())
    week_end = week_start + timedelta(days=6)

    employees = db.execute(
        select(User).where(User.role == UserRole.EMPLOYEE).order_by(User.full_name.asc())
    ).scalars().all()

    summaries: list[HRWeeklyTimesheetEmployeeSummary] = []
    for emp in employees:
        timesheets = db.execute(
            select(DailyTimesheet).where(
                DailyTimesheet.employee_id == emp.id,
                DailyTimesheet.work_date >= week_start,
                DailyTimesheet.work_date <= week_end,
            )
        ).scalars().all()

        sessions = db.execute(
            select(WorkSession).where(
                WorkSession.employee_id == emp.id,
                WorkSession.work_date >= week_start,
                WorkSession.work_date <= week_end,
                WorkSession.status == WorkSessionStatus.COMPLETED,
            )
        ).scalars().all()

        task_minutes = sum(ts.total_minutes for ts in timesheets)
        att_minutes = sum(max(0, s.actual_work_seconds) // 60 for s in sessions)

        summaries.append(
            HRWeeklyTimesheetEmployeeSummary(
                employee_id=emp.id,
                employee_name=emp.full_name,
                employee_email=emp.email,
                daily_timesheets_count=len(timesheets),
                submitted_count=sum(1 for t in timesheets if t.status == TimesheetStatus.SUBMITTED),
                approved_count=sum(1 for t in timesheets if t.status == TimesheetStatus.APPROVED),
                rejected_count=sum(1 for t in timesheets if t.status == TimesheetStatus.REJECTED),
                draft_count=sum(1 for t in timesheets if t.status == TimesheetStatus.DRAFT),
                total_task_minutes=task_minutes,
                total_task_hours_decimal=_minutes_to_decimal_hours(task_minutes),
                verified_attendance_minutes=att_minutes,
                verified_attendance_hours_decimal=_minutes_to_decimal_hours(att_minutes),
            )
        )

    return HRWeeklyTimesheetReportResponse(
        week_start=week_start,
        week_end=week_end,
        employees=summaries,
    )
