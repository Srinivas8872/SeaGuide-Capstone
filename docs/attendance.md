# SeaGuide – Attendance & Work Management (Phase 5B)

## Overview

Phase 5B implements explicit employee work-session and break tracking, backend-computed working-time calculations, and HR/Admin attendance monitoring. Login/logout events never start or stop work sessions.

## Attendance Workflow & State Transitions

```text
Not Started ──(POST /start-work)──► Working ──(POST /start-break)──► On Break
                                      ▲                                 │
                                      └────────(POST /end-break)────────┘
                                      │
                               (POST /end-work)
                                      ▼
                                  Completed
```

Rules enforced on the backend:
- Employees cannot start multiple active (`In Progress`) work sessions (`409 Conflict`).
- Breaks cannot start without an active work session (`400 Bad Request`).
- A second break cannot start while a break is already active (`409 Conflict`).
- Ending a break requires an active break (`400 Bad Request`).
- Ending work while a break is active is blocked (`409 Conflict`) until the break is ended.

## Database Models (`backend/app/modules/attendance/models.py`)

- **`WorkSession`** (`work_sessions`):
  - `id`, `employee_id` (FK -> `users.id`), `work_date`, `start_time`, `end_time`, `total_duration_seconds`, `total_break_seconds`, `actual_work_seconds`, `status` (`In Progress` | `Completed`), `created_at`, `updated_at`.
  - Relationship: `breaks` (`WorkBreak`, ordered by `start_time`).
- **`WorkBreak`** (`work_breaks`):
  - `id`, `work_session_id` (FK -> `work_sessions.id`), `start_time`, `end_time`, `duration_seconds`, `created_at`.

## Working-Time Calculation

- All timestamps are generated on the backend in **UTC** and stored in SQLite.
- On `end-break`: `break_duration = max(0, end_time - start_time)` in seconds.
- On `end-work`:
  - `total_duration_seconds = max(0, end_time - start_time)`
  - `total_break_seconds = sum(break.duration_seconds for break in session.breaks)`
  - `actual_work_seconds = max(0, total_duration_seconds - total_break_seconds)`
- Default working days (`Monday`–`Friday`) and targets (`daily_work_target_hours=8.0`, `weekly_work_target_hours=40.0`) are configurable in `backend/app/core/config.py`.
- The frontend formats all UTC timestamps in **`Asia/Kolkata` (IST)** using `Intl.DateTimeFormat`.

## API Endpoints (`/api/attendance`)

### Employee Endpoints (`get_current_user` + CSRF on state-changing routes)
- `POST /api/attendance/start-work` (`201`) — Start a new work session.
- `POST /api/attendance/start-break` (`201`) — Start a break in the active session.
- `POST /api/attendance/end-break` (`200`) — End the active break and accumulate break duration.
- `POST /api/attendance/end-work` (`200`) — End the active session and calculate total/break/actual durations.
- `GET /api/attendance/status` (`200`) — Current state (`not_started`, `working`, `on_break`, `completed`) and active/latest session.
- `GET /api/attendance/today` (`200`) — Today's aggregated totals and sessions.
- `GET /api/attendance/history` (`200`) — Current employee's work-session history.
- `GET /api/attendance/weekly-summary` (`200`) — Current week Monday–Sunday breakdown and target.

### HR / Admin Endpoints (`require_roles(UserRole.HR, UserRole.ADMIN)`)
- `GET /api/attendance/hr/employees` (`200`) — Employee attendance summaries.
- `GET /api/attendance/hr/employees/{employee_id}/history` (`200`) — Individual employee's weekly summary and session history.
- `GET /api/attendance/hr/reports` (`200`) — Organization-wide attendance overview and employee working-hour breakdown.

## Access Rules & Security

- Employees can access only their own attendance records.
- HR/Admin endpoints enforce `UserRole.HR` or `UserRole.ADMIN` (`403 Forbidden` for employees).
- No endpoint accepts client-supplied durations or timestamps, and no endpoint allows arbitrary editing of recorded durations.

## Testing

```powershell
.\backend\.venv\Scripts\python.exe -m pytest tests\backend -v
cd frontend
npm run lint
npm run build
```
