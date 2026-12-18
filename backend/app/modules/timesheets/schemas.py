from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.modules.timesheets.models import TimesheetStatus


class DailyTimesheetCreateRequest(BaseModel):
    work_date: date
    employee_comments: str | None = Field(default=None, max_length=2000)


class TimesheetEntryCreateRequest(BaseModel):
    work_date: date | None = None
    module_or_project: str = Field(..., min_length=1, max_length=150)
    task_title: str = Field(..., min_length=2, max_length=200)
    task_description: str = Field(..., min_length=2, max_length=4000)
    hours: int = Field(default=0, ge=0, le=24)
    minutes: int = Field(default=0, ge=0, le=59)

    @model_validator(mode="after")
    def validate_positive_duration(self) -> "TimesheetEntryCreateRequest":
        if (self.hours * 60 + self.minutes) <= 0:
            raise ValueError("Time spent must be greater than 0 minutes.")
        return self


class TimesheetEntryUpdateRequest(BaseModel):
    module_or_project: str | None = Field(default=None, min_length=1, max_length=150)
    task_title: str | None = Field(default=None, min_length=2, max_length=200)
    task_description: str | None = Field(default=None, min_length=2, max_length=4000)
    hours: int | None = Field(default=None, ge=0, le=24)
    minutes: int | None = Field(default=None, ge=0, le=59)


class DailyTimesheetSubmitRequest(BaseModel):
    employee_comments: str | None = Field(default=None, max_length=2000)
    confirm_unaccounted_hours: bool = False


class HRRejectTimesheetRequest(BaseModel):
    hr_comments: str = Field(..., min_length=3, max_length=2000)


class HRApproveTimesheetRequest(BaseModel):
    hr_comments: str | None = Field(default=None, max_length=2000)


class TimesheetEntryResponse(BaseModel):
    id: int
    timesheet_id: int
    work_date: date
    module_or_project: str
    task_title: str
    task_description: str
    minutes_spent: int
    hours_part: int
    minutes_part: int
    total_hours_decimal: Decimal
    is_ai_suggested: bool
    created_at: datetime
    updated_at: datetime


class DailyTimesheetSummaryResponse(BaseModel):
    timesheet_id: int
    work_date: date
    status: TimesheetStatus
    verified_attendance_minutes: int
    verified_attendance_hours_decimal: Decimal
    total_task_minutes: int
    total_task_hours_decimal: Decimal
    unaccounted_minutes: int
    has_unaccounted_hours: bool
    unaccounted_warning: str | None = None
    has_attendance_record: bool


class DailyTimesheetResponse(BaseModel):
    id: int
    employee_id: int
    employee_name: str
    employee_email: str
    work_date: date
    total_minutes: int
    total_hours_decimal: Decimal
    verified_attendance_minutes: int
    verified_attendance_hours_decimal: Decimal
    unaccounted_minutes: int
    status: TimesheetStatus
    employee_comments: str | None
    hr_comments: str | None
    submitted_at: datetime | None
    reviewed_at: datetime | None
    reviewed_by: int | None
    created_at: datetime
    updated_at: datetime
    entries: list[TimesheetEntryResponse] = Field(default_factory=list)


class AIDraftSuggestionItem(BaseModel):
    module_or_project: str
    task_title: str
    task_description: str
    minutes_spent: int = 0
    duration_uncertain: bool = True
    source: str


class AIDraftGenerationResponse(BaseModel):
    timesheet_id: int
    work_date: date
    ai_provider_configured: bool
    generator_mode: str
    available_sources: list[str]
    missing_sources: list[str]
    notes: list[str]
    added_entries_count: int
    suggestions: list[AIDraftSuggestionItem]
    timesheet: DailyTimesheetResponse


class HRWeeklyTimesheetEmployeeSummary(BaseModel):
    employee_id: int
    employee_name: str
    employee_email: str
    daily_timesheets_count: int
    submitted_count: int
    approved_count: int
    rejected_count: int
    draft_count: int
    total_task_minutes: int
    total_task_hours_decimal: Decimal
    verified_attendance_minutes: int
    verified_attendance_hours_decimal: Decimal


class HRWeeklyTimesheetReportResponse(BaseModel):
    week_start: date
    week_end: date
    employees: list[HRWeeklyTimesheetEmployeeSummary] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)
