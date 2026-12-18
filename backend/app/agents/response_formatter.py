from datetime import date, datetime
from typing import Any


def _format_seconds(seconds: int | None) -> str:
    if seconds is None:
        return "Unavailable"
    secs = max(0, int(seconds))
    hours = secs // 3600
    minutes = (secs % 3600) // 60
    if hours > 0 and minutes > 0:
        return f"{hours}h {minutes}m"
    if hours > 0:
        return f"{hours}h"
    return f"{minutes}m"


def _format_minutes(minutes: int | None) -> str:
    if minutes is None:
        return "Unavailable"
    mins = max(0, int(minutes))
    hours = mins // 60
    rem = mins % 60
    if hours > 0 and rem > 0:
        return f"{hours}h {rem}m"
    if hours > 0:
        return f"{hours}h"
    return f"{rem}m"


def _format_date(raw: Any, long_month: bool = False) -> str:
    if not raw:
        return "Unavailable"
    try:
        parsed = date.fromisoformat(str(raw)[:10])
        return parsed.strftime("%d %B" if long_month else "%d %b")
    except ValueError:
        return str(raw)


def _derive_module_status(progress: dict[str, Any]) -> str:
    if progress.get("is_completed"):
        return "Completed"
    if progress.get("hands_on_completed") or progress.get("theory_completed"):
        return "In Progress"
    return "Not Started"


def format_learning_progress(result: dict[str, Any]) -> str:
    total = int(result.get("total_modules") or 0)
    completed = int(result.get("completed_modules") or 0)
    pending = int(result.get("pending_modules") or 0)

    if total == 0:
        return (
            "**Your Learning Progress**\n\n"
            "You do not have any assigned learning modules yet."
        )

    lines = [
        "**Your Learning Progress**",
        "",
        f"- Total modules: {total}",
        f"- Completed: {completed}",
        f"- Pending: {pending}",
        "",
    ]
    if pending == 0:
        lines.append(f"**Progress:** You have completed all {total} assigned modules.")
    else:
        lines.append(
            f"**Progress:** You have completed {completed} out of {total} assigned modules. "
            "Continue with your pending modules."
        )
    return "\n".join(lines)


def format_pending_modules(result: dict[str, Any]) -> str:
    modules = result.get("pending_modules") or []
    count = int(result.get("pending_count") if result.get("pending_count") is not None else len(modules))

    if not modules or count == 0:
        return "**Your Pending Modules**\n\nYou have no pending learning modules."

    lines = ["**Your Pending Modules**", ""]
    for idx, mod in enumerate(modules, start=1):
        title = mod.get("title") or "Untitled Module"
        status = _derive_module_status(mod.get("progress") or {})
        lines.append(f"{idx}. {title} – {status}")

    lines.append("")
    lines.append(f"You have {count} module(s) remaining.")
    return "\n".join(lines)


def format_attendance_summary(result: dict[str, Any]) -> str:
    today = result.get("today") or {}
    weekly = result.get("weekly") or {}
    days = weekly.get("days") or []

    lines = ["**Attendance Summary**", ""]
    week_start = weekly.get("week_start")
    week_end = weekly.get("week_end")
    if week_start and week_end:
        lines.append(f"Week: {_format_date(week_start)} – {_format_date(week_end)}")
        lines.append("")

    active_days = [d for d in days if (d.get("sessions_count") or 0) > 0]
    if active_days:
        lines.append("| Date | Work Duration | Break Duration | Status |")
        lines.append("|---|---:|---:|---|")
        for d in active_days:
            d_label = _format_date(d.get("work_date"))
            w_dur = _format_seconds(d.get("actual_work_seconds"))
            b_dur = _format_seconds(d.get("total_break_seconds"))
            status = "Recorded"
            if d.get("work_date") == today.get("work_date"):
                state_map = {
                    "working": "Working",
                    "on_break": "On Break",
                    "completed": "Completed",
                    "not_started": "Not Started",
                }
                status = state_map.get(today.get("state", ""), "Recorded")
            lines.append(f"| {d_label} | {w_dur} | {b_dur} | {status} |")
        lines.append("")
    elif today:
        lines.append(
            f"- Today ({_format_date(today.get('work_date'))}): "
            f"Work {_format_seconds(today.get('actual_work_seconds'))}, "
            f"Break {_format_seconds(today.get('total_break_seconds'))}"
        )
        lines.append("")
    else:
        return "**Attendance Summary**\n\nNo attendance work sessions are recorded yet."

    if weekly.get("actual_work_seconds") is not None:
        lines.append(
            f"**Weekly Total:** {_format_seconds(weekly.get('actual_work_seconds'))} "
            f"(Breaks: {_format_seconds(weekly.get('total_break_seconds'))})"
        )
    return "\n".join(lines)


def format_daily_activities(result: dict[str, Any]) -> str:
    work_date = _format_date(result.get("work_date"), long_month=True)
    activities = result.get("activities") or []

    if not activities:
        return (
            f"**Daily Activities – {work_date}**\n\n"
            "No recorded learning or task activities were found for this date."
        )

    lines = [f"**Daily Activities – {work_date}**", ""]
    for idx, act in enumerate(activities, start=1):
        title = act.get("task_title") or "Activity"
        desc = act.get("task_description") or "No description available."
        mins = act.get("minutes_spent")
        dur_text = _format_minutes(mins) if (mins and mins > 0) else "Duration not recorded"
        lines.append(f"{idx}. **{title}** – {desc} ({dur_text})")
    return "\n".join(lines)


def _format_single_timesheet(ts: dict[str, Any]) -> str:
    date_label = _format_date(ts.get("work_date"), long_month=True)
    status = ts.get("status") or "Draft"
    total_mins = ts.get("total_minutes")
    entries = ts.get("entries") or []

    lines = [
        f"**Daily Timesheet – {date_label}**",
        "",
        f"- Status: {status}",
        f"- Total recorded time: {_format_minutes(total_mins)}",
        f"- Entries: {len(entries)}",
    ]

    if ts.get("verified_attendance_minutes") is not None:
        lines.append(
            f"- Verified attendance time: {_format_minutes(ts.get('verified_attendance_minutes'))}"
        )

    if entries:
        lines.extend(["", "| Task | Description | Duration |", "|---|---|---:|"])
        for e in entries:
            title = e.get("task_title") or e.get("module_or_project") or "Task"
            desc = e.get("task_description") or "—"
            dur = _format_minutes(e.get("minutes_spent"))
            lines.append(f"| {title} | {desc} | {dur} |")

    lines.append("")
    if status in ("Draft", "Rejected"):
        lines.append("**Next step:** Review and confirm your timesheet before submitting it.")
    elif status == "Submitted":
        lines.append("**Status note:** Your timesheet is submitted and awaiting HR review.")
    elif status == "Approved":
        lines.append("**Status note:** Your timesheet has been approved.")
    return "\n".join(lines)


def format_timesheet_status(result: dict[str, Any]) -> str:
    if result.get("mode") == "existing_timesheet" and result.get("timesheet"):
        return _format_single_timesheet(result["timesheet"])

    if result.get("mode") == "preview_only":
        date_label = _format_date(result.get("work_date"), long_month=True)
        suggestions = result.get("suggestions") or []
        if not suggestions:
            return (
                f"**Daily Timesheet Draft – {date_label}**\n\n"
                "No daily timesheet exists yet and no recorded activities were found to prefill."
            )
        lines = [f"**Daily Timesheet Draft Preview – {date_label}**", ""]
        for idx, s in enumerate(suggestions, start=1):
            lines.append(f"{idx}. **{s.get('task_title')}** – {s.get('task_description')}")
        lines.append("")
        lines.append("**Next step:** Create your daily timesheet and confirm time spent for each entry.")
        return "\n".join(lines)

    sheets = result.get("timesheets") or []
    if not sheets:
        return "**Daily Timesheet Status**\n\nNo daily timesheets were found."
    if len(sheets) == 1:
        return _format_single_timesheet(sheets[0])

    lines = ["**Your Daily Timesheets**", "", "| Date | Entries | Total Time | Status |", "|---|---:|---:|---|"]
    for ts in sheets[:7]:
        lines.append(
            f"| {_format_date(ts.get('work_date'))} | {len(ts.get('entries') or [])} | "
            f"{_format_minutes(ts.get('total_minutes'))} | {ts.get('status') or 'Draft'} |"
        )
    return "\n".join(lines)


def format_knowledge_answer(result: dict[str, Any]) -> str:
    sufficient = bool(result.get("sufficient_context"))
    answer = (result.get("answer") or "").strip()
    sources = result.get("sources") or []

    if not sufficient or not answer:
        return (
            "I could not find reliable information in the available SeaGuide knowledge base "
            "to answer your question."
        )

    lines = [answer]
    if sources:
        lines.extend(["", "**Sources:**"])
        seen: set[str] = set()
        for src in sources:
            title = src.get("title") or "SeaGuide Document"
            if title in seen:
                continue
            seen.add(title)
            lines.append(f"- {title}")
    return "\n".join(lines)


def format_hr_report(tool_name: str, result: dict[str, Any]) -> str:
    if tool_name == "get_employee_learning_report":
        if "employee" in result and "modules" in result:
            emp = result["employee"]
            mods = result.get("modules") or []
            lines = [f"**Learning Report – {emp.get('full_name', 'Employee')}**", ""]
            if not mods:
                lines.append("No learning modules are assigned to this employee.")
                return "\n".join(lines)
            lines.extend(["| Module | Best Score | Attempts | Status |", "|---|---:|---:|---|"])
            for m in mods:
                score = f"{m['best_score']}%" if m.get("best_score") is not None else "—"
                status = "Completed" if m.get("is_completed") else "Pending"
                lines.append(
                    f"| {m.get('module_title')} | {score} | {m.get('attempts_count', 0)} | {status} |"
                )
            return "\n".join(lines)

        reports = result.get("reports") or []
        if not reports:
            return "**Employee Learning Report**\n\nNo learning assignments found."
        lines = [
            "**Employee Learning Report**",
            "",
            f"Showing {len(reports)} module assignment(s).",
            "",
            "| Employee | Module | Best Score | Status |",
            "|---|---|---:|---|",
        ]
        for r in reports[:15]:
            score = f"{r['best_score']}%" if r.get("best_score") is not None else "—"
            status = "Completed" if r.get("is_completed") else "Pending"
            lines.append(f"| {r.get('employee_name')} | {r.get('module_title')} | {score} | {status} |")
        return "\n".join(lines)

    if tool_name == "get_employee_attendance_summary":
        employees = result.get("employees")
        if employees is not None:
            if not employees:
                return "**Employee Attendance Report**\n\nNo employee attendance records found."
            lines = [
                "**Employee Attendance Overview**",
                "",
                f"- Total employees: {result.get('total_employees', len(employees))}",
                f"- Currently working: {result.get('currently_working_count', 0)}",
                f"- On break: {result.get('currently_on_break_count', 0)}",
                "",
                "| Employee | Today Work | Weekly Work | Status |",
                "|---|---:|---:|---|",
            ]
            for e in employees[:15]:
                lines.append(
                    f"| {e.get('full_name')} | {_format_seconds(e.get('today_actual_work_seconds'))} | "
                    f"{_format_seconds(e.get('weekly_actual_work_seconds'))} | {e.get('current_state', '—')} |"
                )
            return "\n".join(lines)

        sessions = result.get("sessions") or []
        name = result.get("full_name") or "Employee"
        if not sessions:
            return f"**Attendance History – {name}**\n\nNo work sessions recorded."
        lines = [
            f"**Attendance History – {name}**",
            "",
            "| Date | Work Duration | Break Duration | Status |",
            "|---|---:|---:|---|",
        ]
        for s in sessions[:10]:
            lines.append(
                f"| {_format_date(s.get('work_date'))} | {_format_seconds(s.get('actual_work_seconds'))} | "
                f"{_format_seconds(s.get('total_break_seconds'))} | {s.get('status')} |"
            )
        return "\n".join(lines)

    if tool_name in ("get_employee_timesheet_status", "get_pending_timesheet_reviews"):
        sheets = result.get("timesheets") or []
        heading = (
            "**Pending Timesheet Reviews**"
            if tool_name == "get_pending_timesheet_reviews"
            else "**Employee Daily Timesheets**"
        )
        if not sheets:
            return f"{heading}\n\nNo matching daily timesheets found."
        lines = [
            heading,
            "",
            f"Found {len(sheets)} timesheet(s).",
            "",
            "| Employee | Date | Task Time | Verified Attendance | Status |",
            "|---|---|---:|---:|---|",
        ]
        for ts in sheets[:15]:
            lines.append(
                f"| {ts.get('employee_name')} | {_format_date(ts.get('work_date'))} | "
                f"{_format_minutes(ts.get('total_minutes'))} | "
                f"{_format_minutes(ts.get('verified_attendance_minutes'))} | {ts.get('status')} |"
            )
        if tool_name == "get_pending_timesheet_reviews":
            lines.extend(["", "**Next step:** Open HR Timesheets to review and approve or reject submitted entries."])
        return "\n".join(lines)

    return "Report retrieved."


def format_tool_response(tool_name: str | None, tool_result: dict[str, Any] | None) -> str:
    """Convert structured MCP tool output into a clean, human-readable Markdown response."""
    if not tool_result:
        return "No information was returned for your request."

    if tool_name == "get_my_learning_progress":
        return format_learning_progress(tool_result)
    if tool_name == "list_my_pending_modules":
        return format_pending_modules(tool_result)
    if tool_name == "get_my_attendance_summary":
        return format_attendance_summary(tool_result)
    if tool_name == "get_my_daily_activities":
        return format_daily_activities(tool_result)
    if tool_name in ("get_my_timesheet_status", "get_my_timesheet_draft"):
        return format_timesheet_status(tool_result)
    if tool_name == "search_knowledge":
        return format_knowledge_answer(tool_result)
    if tool_name in (
        "get_employee_learning_report",
        "get_employee_attendance_summary",
        "get_employee_timesheet_status",
        "get_pending_timesheet_reviews",
    ):
        return format_hr_report(tool_name, tool_result)
    if tool_name == "request_hr_assistance":
        return str(
            tool_result.get("message")
            or "Your HR assistance request has been processed."
        )

    return "Your request has been processed."
