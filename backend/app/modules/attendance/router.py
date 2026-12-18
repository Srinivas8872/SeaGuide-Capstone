from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User, UserRole
from app.modules.attendance import service
from app.modules.attendance.schemas import (
    AttendanceStatusResponse,
    HRAttendanceReportResponse,
    HREmployeeAttendanceHistoryResponse,
    HREmployeeAttendanceSummary,
    TodayAttendanceSummaryResponse,
    WeeklySummaryResponse,
    WorkBreakResponse,
    WorkSessionResponse,
)
from app.modules.auth.dependencies import (
    get_current_user,
    require_roles,
    verify_csrf_for_cookie_auth,
)

router = APIRouter(prefix="/api/attendance", tags=["Attendance & Work Management"])


# --- Employee Endpoints ---


@router.post(
    "/start-work",
    response_model=WorkSessionResponse,
    status_code=status.HTTP_201_CREATED,
)
def start_work(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: None = Depends(verify_csrf_for_cookie_auth),
) -> WorkSessionResponse:
    return service.start_work(db, current_user)


@router.post(
    "/start-break",
    response_model=WorkBreakResponse,
    status_code=status.HTTP_201_CREATED,
)
def start_break(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: None = Depends(verify_csrf_for_cookie_auth),
) -> WorkBreakResponse:
    return service.start_break(db, current_user)


@router.post("/end-break", response_model=WorkBreakResponse)
def end_break(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: None = Depends(verify_csrf_for_cookie_auth),
) -> WorkBreakResponse:
    return service.end_break(db, current_user)


@router.post("/end-work", response_model=WorkSessionResponse)
def end_work(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: None = Depends(verify_csrf_for_cookie_auth),
) -> WorkSessionResponse:
    return service.end_work(db, current_user)


@router.get("/status", response_model=AttendanceStatusResponse)
def get_attendance_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AttendanceStatusResponse:
    return service.get_status(db, current_user)


@router.get("/today", response_model=TodayAttendanceSummaryResponse)
def get_today_attendance(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TodayAttendanceSummaryResponse:
    return service.get_today_summary(db, current_user)


@router.get("/history", response_model=list[WorkSessionResponse])
def get_attendance_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[WorkSessionResponse]:
    return service.get_history(db, current_user.id)


@router.get("/weekly-summary", response_model=WeeklySummaryResponse)
def get_weekly_attendance_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> WeeklySummaryResponse:
    return service.get_weekly_summary(db, current_user.id)


# --- HR / Admin Endpoints ---


@router.get("/hr/employees", response_model=list[HREmployeeAttendanceSummary])
def list_hr_employees_attendance(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
) -> list[HREmployeeAttendanceSummary]:
    return service.get_hr_employees_attendance(db)


@router.get(
    "/hr/employees/{employee_id}/history",
    response_model=HREmployeeAttendanceHistoryResponse,
)
def get_hr_employee_attendance_history(
    employee_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
) -> HREmployeeAttendanceHistoryResponse:
    return service.get_hr_employee_history(db, employee_id)


@router.get("/hr/reports", response_model=HRAttendanceReportResponse)
def get_hr_attendance_reports(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
) -> HRAttendanceReportResponse:
    return service.get_hr_attendance_reports(db)
