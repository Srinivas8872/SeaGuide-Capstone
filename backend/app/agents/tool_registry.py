from app.mcp.schemas import ToolMetadata, ToolPermissionLevel
from app.mcp.server import discover_mcp_tools

TOOL_CATALOG: dict[str, ToolMetadata] = {
    "search_knowledge": ToolMetadata(
        name="search_knowledge",
        description="Search authorized SeaGuide learning modules and company policies.",
        permission_level=ToolPermissionLevel.READ_ONLY,
        allowed_roles=["Employee", "HR", "Admin"],
        parameters={"query": "Question or search topic"},
    ),
    "get_my_learning_progress": ToolMetadata(
        name="get_my_learning_progress",
        description="Get the current user's learning progress summary.",
        permission_level=ToolPermissionLevel.READ_ONLY,
        allowed_roles=["Employee", "HR", "Admin"],
    ),
    "list_my_pending_modules": ToolMetadata(
        name="list_my_pending_modules",
        description="List pending learning modules for the current user.",
        permission_level=ToolPermissionLevel.READ_ONLY,
        allowed_roles=["Employee", "HR", "Admin"],
    ),
    "get_my_attendance_summary": ToolMetadata(
        name="get_my_attendance_summary",
        description="Get today's and this week's attendance summary.",
        permission_level=ToolPermissionLevel.READ_ONLY,
        allowed_roles=["Employee", "HR", "Admin"],
    ),
    "get_my_daily_activities": ToolMetadata(
        name="get_my_daily_activities",
        description="Inspect recorded learning and attendance activities for a date.",
        permission_level=ToolPermissionLevel.READ_ONLY,
        allowed_roles=["Employee", "HR", "Admin"],
        parameters={"work_date": "Optional YYYY-MM-DD"},
    ),
    "get_my_timesheet_status": ToolMetadata(
        name="get_my_timesheet_status",
        description="Get the current user's daily timesheet statuses.",
        permission_level=ToolPermissionLevel.READ_ONLY,
        allowed_roles=["Employee", "HR", "Admin"],
        parameters={"work_date": "Optional YYYY-MM-DD"},
    ),
    "get_my_timesheet_draft": ToolMetadata(
        name="get_my_timesheet_draft",
        description="View an existing daily timesheet or preview an activity draft.",
        permission_level=ToolPermissionLevel.READ_ONLY,
        allowed_roles=["Employee", "HR", "Admin"],
        parameters={"work_date": "Optional YYYY-MM-DD"},
    ),
    "request_hr_assistance": ToolMetadata(
        name="request_hr_assistance",
        description="Log an HR assistance request (requires explicit user confirmation).",
        permission_level=ToolPermissionLevel.WRITE_SENSITIVE,
        allowed_roles=["Employee", "HR", "Admin"],
        requires_confirmation=True,
        parameters={"topic": "Short topic", "details": "Request details"},
    ),
    "get_employee_learning_report": ToolMetadata(
        name="get_employee_learning_report",
        description="HR/Admin only: View employee learning progress and quiz results.",
        permission_level=ToolPermissionLevel.READ_ONLY,
        allowed_roles=["HR", "Admin"],
        parameters={"employee_id": "Optional integer employee ID"},
    ),
    "get_employee_attendance_summary": ToolMetadata(
        name="get_employee_attendance_summary",
        description="HR/Admin only: View employee attendance summaries and history.",
        permission_level=ToolPermissionLevel.READ_ONLY,
        allowed_roles=["HR", "Admin"],
        parameters={"employee_id": "Optional integer employee ID"},
    ),
    "get_employee_timesheet_status": ToolMetadata(
        name="get_employee_timesheet_status",
        description="HR/Admin only: View employee daily timesheet statuses.",
        permission_level=ToolPermissionLevel.READ_ONLY,
        allowed_roles=["HR", "Admin"],
        parameters={"employee_id": "Optional integer employee ID", "work_date": "Optional YYYY-MM-DD"},
    ),
    "get_pending_timesheet_reviews": ToolMetadata(
        name="get_pending_timesheet_reviews",
        description="HR/Admin only: List submitted timesheets awaiting HR review.",
        permission_level=ToolPermissionLevel.READ_ONLY,
        allowed_roles=["HR", "Admin"],
    ),
}


def get_tools_for_role(role: str) -> list[ToolMetadata]:
    return [meta for meta in TOOL_CATALOG.values() if role in meta.allowed_roles]


async def discover_permitted_tools(role: str) -> list[ToolMetadata]:
    """Discover tools from the live FastMCP server and filter by role permissions."""
    discovered = await discover_mcp_tools()
    discovered_names = {item["name"] for item in discovered}
    return [
        meta
        for meta in get_tools_for_role(role)
        if meta.name in discovered_names
    ]
