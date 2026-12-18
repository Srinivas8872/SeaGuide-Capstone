from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.modules.attendance.models import WorkSessionStatus


class WorkBreakResponse(BaseModel):
    id: int
    work_session_id: int
    start_time: datetime
    end_time: datetime | None
    duration_seconds: int

    model_config = ConfigDict(from_attributes=True)


class WorkSessionResponse(BaseModel):
    id: int
    employee_id: int
    work_date: date
    start_time: datetime
    end_time: datetime | None
    total_duration_seconds: int
    total_break_seconds: int
    actual_work_seconds: int
    status: WorkSessionStatus
    breaks: list[WorkBreakResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class AttendanceStatusResponse(BaseModel):
    state: str  # "not_started" | "working" | "on_break" | "completed"
    active_session: WorkSessionResponse | None = None
    active_break: WorkBreakResponse | None = None
    latest_today_session: WorkSessionResponse | None = None


class TodayAttendanceSummaryResponse(BaseModel):
    work_date: date
    state: str
    sessions_count: int
    total_duration_seconds: int
    total_break_seconds: int
    actual_work_seconds: int
    daily_target_seconds: int
    sessions: list[WorkSessionResponse] = Field(default_factory=list)


class DailyBreakdownItem(BaseModel):
    work_date: date
    day_name: str
    is_working_day: bool
    total_duration_seconds: int
    total_break_seconds: int
    actual_work_seconds: int
    sessions_count: int


class WeeklySummaryResponse(BaseModel):
    week_start: date
    week_end: date
    working_days: list[str]
    weekly_target_seconds: int
    total_duration_seconds: int
    total_break_seconds: int
    actual_work_seconds: int
    days: list[DailyBreakdownItem] = Field(default_factory=list)


class HREmployeeAttendanceSummary(BaseModel):
    employee_id: int
    full_name: str
    email: str
    is_active: bool
    current_state: str
    today_actual_work_seconds: int
    today_break_seconds: int
    weekly_actual_work_seconds: int
    completed_sessions_count: int


class HREmployeeAttendanceHistoryResponse(BaseModel):
    employee_id: int
    full_name: str
    email: str
    current_state: str
    weekly_summary: WeeklySummaryResponse
    sessions: list[WorkSessionResponse] = Field(default_factory=list)


class HRAttendanceReportResponse(BaseModel):
    work_date: date
    total_employees: int
    currently_working_count: int
    currently_on_break_count: int
    completed_today_count: int
    daily_target_seconds: int
    weekly_target_seconds: int
    employees: list[HREmployeeAttendanceSummary] = Field(default_factory=list)
