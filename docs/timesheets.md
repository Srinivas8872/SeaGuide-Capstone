# SeaGuide – Daily AI-Assisted Timesheet Management (Phase 5C)

## Overview

Phase 5C implements **Daily Timesheets** integrated with Phase 5B Attendance & Work Management and a clean AI draft-generation boundary (`backend/app/ai/timesheet/`).

## Daily Workflow

1. **Create Daily Timesheet**: Employee creates one daily timesheet per working date (`POST /api/timesheets/daily`).
2. **Optional AI-Assisted Draft**: Employee clicks **Generate Daily Timesheet Draft** (`POST /api/timesheets/daily/{id}/generate-draft`).
   - Currently implemented via `StructuredActivityDraftGenerator` (`generator_mode="activity_collector_placeholder"`, `ai_provider_configured=False`).
   - Inspects real Phase 5B Attendance and Phase 5A Learning records for that date.
   - Reports available and missing activity sources honestly.
   - Never fabricates tasks or durations (suggested entries default to `0m` for employee confirmation).
   - Groq/LLM summarization is intentionally deferred to Phase 6 AI integration.
3. **Manual Entry & Editing**: Employee adds, edits, or deletes `TimesheetEntry` items (stored in integer `minutes_spent` to avoid floating-point errors).
4. **Attendance Validation**:
   - Verified daily working minutes are computed strictly from completed `WorkSession.actual_work_seconds` on `work_date` (excluding breaks).
   - Total task minutes cannot exceed verified attendance minutes.
   - If task minutes are lower than verified attendance minutes, the unaccounted time is highlighted and requires explicit employee confirmation before submission.
5. **Submission & Review**:
   - `Draft` -> `Submitted` (read-only for employee).
   - `Submitted` -> `Approved` (finalized, read-only) or `Rejected` (mandatory `hr_comments`).
   - `Rejected` -> employee can edit and resubmit.

## Database Models (`backend/app/modules/timesheets/models.py`)

- **`DailyTimesheet`** (`daily_timesheets`): `id`, `employee_id`, `work_date`, `total_minutes`, `status` (`Draft` | `Submitted` | `Approved` | `Rejected`), `employee_comments`, `hr_comments`, `submitted_at`, `reviewed_at`, `reviewed_by`, timestamps; `UniqueConstraint(employee_id, work_date)`.
- **`TimesheetEntry`** (`timesheet_entries`): `id`, `timesheet_id`, `work_date`, `module_or_project`, `task_title`, `task_description`, `minutes_spent`, `is_ai_suggested`, timestamps.

## API Endpoints (`/api/timesheets`)

### Employee
- `POST /api/timesheets/daily` (`201`)
- `GET /api/timesheets/daily` (`200`)
- `GET /api/timesheets/daily/{timesheet_id}` (`200`)
- `GET /api/timesheets/daily/{timesheet_id}/summary` (`200`)
- `POST /api/timesheets/daily/{timesheet_id}/generate-draft` (`200`)
- `POST /api/timesheets/daily/{timesheet_id}/entries` (`201`)
- `PUT /api/timesheets/daily/{timesheet_id}/entries/{entry_id}` (`200`)
- `DELETE /api/timesheets/daily/{timesheet_id}/entries/{entry_id}` (`200`)
- `POST /api/timesheets/daily/{timesheet_id}/submit` (`200`)

### HR / Admin (`require_roles(UserRole.HR, UserRole.ADMIN)`)
- `GET /api/timesheets/hr/daily` (`200`, filterable by `employee_id`, `work_date`, `status`)
- `GET /api/timesheets/hr/daily/{timesheet_id}` (`200`)
- `POST /api/timesheets/hr/daily/{timesheet_id}/approve` (`200`)
- `POST /api/timesheets/hr/daily/{timesheet_id}/reject` (`200`, mandatory `hr_comments`)
- `GET /api/timesheets/hr/reports/weekly` (`200`)

## Testing

```powershell
.\backend\.venv\Scripts\python.exe -m pytest tests\backend -v
cd frontend
npm run lint
npm run build
```
