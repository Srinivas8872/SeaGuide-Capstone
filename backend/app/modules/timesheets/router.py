from datetime import date

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User, UserRole
from app.modules.auth.dependencies import (
    get_current_user,
    require_roles,
    verify_csrf_for_cookie_auth,
)
from app.modules.timesheets import service
from app.modules.timesheets.models import TimesheetStatus
from app.modules.timesheets.schemas import (
    AIDraftGenerationResponse,
    DailyTimesheetCreateRequest,
    DailyTimesheetResponse,
    DailyTimesheetSubmitRequest,
    DailyTimesheetSummaryResponse,
    HRApproveTimesheetRequest,
    HRRejectTimesheetRequest,
    HRWeeklyTimesheetReportResponse,
    TimesheetEntryCreateRequest,
    TimesheetEntryUpdateRequest,
)

router = APIRouter(prefix="/api/timesheets", tags=["Daily Timesheets"])


# --- Employee Daily Timesheet Endpoints ---


@router.post(
    "/daily",
    response_model=DailyTimesheetResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_daily_timesheet(
    payload: DailyTimesheetCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: None = Depends(verify_csrf_for_cookie_auth),
) -> DailyTimesheetResponse:
    return service.create_daily_timesheet(db, current_user, payload)


@router.get("/daily", response_model=list[DailyTimesheetResponse])
def list_my_daily_timesheets(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[DailyTimesheetResponse]:
    return service.list_employee_timesheets(db, current_user)


@router.get("/daily/{timesheet_id}", response_model=DailyTimesheetResponse)
def get_my_daily_timesheet(
    timesheet_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DailyTimesheetResponse:
    return service.get_employee_timesheet(db, timesheet_id, current_user)


@router.get("/daily/{timesheet_id}/summary", response_model=DailyTimesheetSummaryResponse)
def get_my_daily_timesheet_summary(
    timesheet_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DailyTimesheetSummaryResponse:
    return service.get_summary(db, timesheet_id, current_user)


@router.post(
    "/daily/{timesheet_id}/generate-draft",
    response_model=AIDraftGenerationResponse,
)
def generate_daily_timesheet_draft(
    timesheet_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: None = Depends(verify_csrf_for_cookie_auth),
) -> AIDraftGenerationResponse:
    return service.generate_daily_draft(db, timesheet_id, current_user)


@router.post(
    "/daily/{timesheet_id}/entries",
    response_model=DailyTimesheetResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_daily_timesheet_entry(
    timesheet_id: int,
    payload: TimesheetEntryCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: None = Depends(verify_csrf_for_cookie_auth),
) -> DailyTimesheetResponse:
    return service.add_entry(db, timesheet_id, current_user, payload)


@router.put(
    "/daily/{timesheet_id}/entries/{entry_id}",
    response_model=DailyTimesheetResponse,
)
def update_daily_timesheet_entry(
    timesheet_id: int,
    entry_id: int,
    payload: TimesheetEntryUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: None = Depends(verify_csrf_for_cookie_auth),
) -> DailyTimesheetResponse:
    return service.update_entry(db, timesheet_id, entry_id, current_user, payload)


@router.delete(
    "/daily/{timesheet_id}/entries/{entry_id}",
    response_model=DailyTimesheetResponse,
)
def delete_daily_timesheet_entry(
    timesheet_id: int,
    entry_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: None = Depends(verify_csrf_for_cookie_auth),
) -> DailyTimesheetResponse:
    return service.delete_entry(db, timesheet_id, entry_id, current_user)


@router.post("/daily/{timesheet_id}/submit", response_model=DailyTimesheetResponse)
def submit_daily_timesheet(
    timesheet_id: int,
    payload: DailyTimesheetSubmitRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: None = Depends(verify_csrf_for_cookie_auth),
) -> DailyTimesheetResponse:
    return service.submit_timesheet(db, timesheet_id, current_user, payload)


# --- HR / Admin Daily & Weekly Review Endpoints ---


@router.get("/hr/daily", response_model=list[DailyTimesheetResponse])
def list_hr_daily_timesheets(
    employee_id: int | None = Query(default=None),
    work_date: date | None = Query(default=None),
    status_filter: TimesheetStatus | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
) -> list[DailyTimesheetResponse]:
    return service.list_hr_daily_timesheets(db, employee_id, work_date, status_filter)


@router.get("/hr/daily/{timesheet_id}", response_model=DailyTimesheetResponse)
def get_hr_daily_timesheet(
    timesheet_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
) -> DailyTimesheetResponse:
    return service.get_hr_daily_timesheet(db, timesheet_id)


@router.post("/hr/daily/{timesheet_id}/approve", response_model=DailyTimesheetResponse)
def approve_hr_daily_timesheet(
    timesheet_id: int,
    payload: HRApproveTimesheetRequest = HRApproveTimesheetRequest(),
    db: Session = Depends(get_db),
    reviewer: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
    _: None = Depends(verify_csrf_for_cookie_auth),
) -> DailyTimesheetResponse:
    return service.approve_timesheet(db, timesheet_id, reviewer, payload)


@router.post("/hr/daily/{timesheet_id}/reject", response_model=DailyTimesheetResponse)
def reject_hr_daily_timesheet(
    timesheet_id: int,
    payload: HRRejectTimesheetRequest,
    db: Session = Depends(get_db),
    reviewer: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
    _: None = Depends(verify_csrf_for_cookie_auth),
) -> DailyTimesheetResponse:
    return service.reject_timesheet(db, timesheet_id, reviewer, payload)


@router.get("/hr/reports/weekly", response_model=HRWeeklyTimesheetReportResponse)
def get_hr_weekly_timesheet_report(
    reference_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
) -> HRWeeklyTimesheetReportResponse:
    return service.get_hr_weekly_report(db, reference_date)
