import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.agents.response_formatter import format_tool_response  # noqa: E402


def _assert_no_raw_json(text: str) -> None:
    assert "{" not in text
    assert "}" not in text
    assert "actual_work_seconds" not in text
    assert "minutes_spent" not in text


def test_learning_progress_and_pending_modules_formatting():
    progress = format_tool_response(
        "get_my_learning_progress",
        {"total_modules": 5, "completed_modules": 2, "pending_modules": 3},
    )
    _assert_no_raw_json(progress)
    assert "**Your Learning Progress**" in progress
    assert "- Total modules: 5" in progress
    assert "2 out of 5 assigned modules" in progress

    pending = format_tool_response(
        "list_my_pending_modules",
        {
            "pending_count": 2,
            "pending_modules": [
                {"title": "Python Fundamentals", "progress": {"theory_completed": False, "is_completed": False}},
                {"title": "RAG Development", "progress": {"theory_completed": True, "is_completed": False}},
            ],
        },
    )
    _assert_no_raw_json(pending)
    assert "1. Python Fundamentals – Not Started" in pending
    assert "2. RAG Development – In Progress" in pending


def test_attendance_summary_and_daily_activities_formatting():
    att = format_tool_response(
        "get_my_attendance_summary",
        {
            "today": {"work_date": "2026-12-17", "state": "completed", "actual_work_seconds": 27000, "total_break_seconds": 2700},
            "weekly": {
                "week_start": "2026-12-14",
                "week_end": "2026-12-20",
                "actual_work_seconds": 27000,
                "total_break_seconds": 2700,
                "days": [
                    {
                        "work_date": "2026-12-17",
                        "sessions_count": 1,
                        "actual_work_seconds": 27000,
                        "total_break_seconds": 2700,
                    }
                ],
            },
        },
    )
    _assert_no_raw_json(att)
    assert "| Date | Work Duration | Break Duration | Status |" in att
    assert "| 17 Dec | 7h 30m | 45m | Completed |" in att

    acts = format_tool_response(
        "get_my_daily_activities",
        {
            "work_date": "2026-12-17",
            "activities": [
                {
                    "task_title": "Security Module – Theory",
                    "task_description": "Completed Theory stage.",
                    "minutes_spent": 0,
                }
            ],
        },
    )
    _assert_no_raw_json(acts)
    assert "1. **Security Module – Theory**" in acts
    assert "Duration not recorded" in acts


def test_timesheet_status_and_knowledge_formatting():
    ts = format_tool_response(
        "get_my_timesheet_status",
        {
            "timesheets": [
                {
                    "work_date": "2026-12-17",
                    "status": "Draft",
                    "total_minutes": 390,
                    "verified_attendance_minutes": 450,
                    "entries": [
                        {"task_title": "Learning Module", "task_description": "Completed training", "minutes_spent": 120},
                        {"task_title": "Project Development", "task_description": "Built API", "minutes_spent": 270},
                    ],
                }
            ]
        },
    )
    _assert_no_raw_json(ts)
    assert "**Daily Timesheet – 17 December**" in ts
    assert "- Status: Draft" in ts
    assert "- Total recorded time: 6h 30m" in ts
    assert "| Learning Module | Completed training | 2h |" in ts
    assert "submitted" not in ts.lower()

    kb = format_tool_response(
        "search_knowledge",
        {
            "sufficient_context": True,
            "answer": "Store GROQ_API_KEY in environment variables.",
            "sources": [{"title": "Security & Secrets Policy"}],
        },
    )
    _assert_no_raw_json(kb)
    assert "Store GROQ_API_KEY in environment variables." in kb
    assert "**Sources:**" in kb
    assert "- Security & Secrets Policy" in kb


def test_empty_missing_fields_and_error_handling():
    empty_pending = format_tool_response("list_my_pending_modules", {"pending_count": 0, "pending_modules": []})
    _assert_no_raw_json(empty_pending)
    assert "no pending learning modules" in empty_pending.lower()

    missing_fields = format_tool_response("get_my_learning_progress", {"total_modules": None})
    _assert_no_raw_json(missing_fields)
    assert "do not have any assigned learning modules" in missing_fields.lower()

    no_kb = format_tool_response("search_knowledge", {"sufficient_context": False, "answer": "", "sources": []})
    _assert_no_raw_json(no_kb)
    assert "could not find reliable information" in no_kb.lower()

    hr_empty = format_tool_response("get_pending_timesheet_reviews", {"pending_count": 0, "timesheets": []})
    _assert_no_raw_json(hr_empty)
    assert "no matching daily timesheets" in hr_empty.lower()
