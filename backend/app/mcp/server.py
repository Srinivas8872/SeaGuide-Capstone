import json
from typing import Any

from fastmcp import Client, FastMCP

from app.mcp import tools

mcp = FastMCP("SeaGuide-MCP")


@mcp.tool()
def search_knowledge(auth_token: str, query: str) -> str:
    """Search authorized SeaGuide learning modules and organizational knowledge."""
    return tools.tool_search_knowledge(auth_token=auth_token, query=query)


@mcp.tool()
def get_my_learning_progress(auth_token: str) -> str:
    """Get the authenticated employee's overall learning progress."""
    return tools.tool_get_my_learning_progress(auth_token=auth_token)


@mcp.tool()
def list_my_pending_modules(auth_token: str) -> str:
    """List pending learning modules for the authenticated employee."""
    return tools.tool_list_my_pending_modules(auth_token=auth_token)


@mcp.tool()
def get_my_attendance_summary(auth_token: str) -> str:
    """Get today's and this week's attendance summary for the authenticated employee."""
    return tools.tool_get_my_attendance_summary(auth_token=auth_token)


@mcp.tool()
def get_my_daily_activities(auth_token: str, work_date: str | None = None) -> str:
    """Inspect recorded learning and attendance activities for the authenticated employee."""
    return tools.tool_get_my_daily_activities(auth_token=auth_token, work_date=work_date)


@mcp.tool()
def get_my_timesheet_status(auth_token: str, work_date: str | None = None) -> str:
    """Get daily timesheet statuses for the authenticated employee."""
    return tools.tool_get_my_timesheet_status(auth_token=auth_token, work_date=work_date)


@mcp.tool()
def get_my_timesheet_draft(auth_token: str, work_date: str | None = None) -> str:
    """View an existing daily timesheet or preview a draft for the authenticated employee."""
    return tools.tool_get_my_timesheet_draft(auth_token=auth_token, work_date=work_date)


@mcp.tool()
def request_hr_assistance(
    auth_token: str, topic: str, details: str, confirmed: bool = False
) -> str:
    """Submit an HR assistance request (requires explicit user confirmation)."""
    return tools.tool_request_hr_assistance(
        auth_token=auth_token, topic=topic, details=details, confirmed=confirmed
    )


@mcp.tool()
def get_employee_learning_report(auth_token: str, employee_id: int | None = None) -> str:
    """HR/Admin only: Retrieve employee learning progress and quiz results."""
    return tools.tool_get_employee_learning_report(auth_token=auth_token, employee_id=employee_id)


@mcp.tool()
def get_employee_attendance_summary(auth_token: str, employee_id: int | None = None) -> str:
    """HR/Admin only: Retrieve employee attendance summaries and history."""
    return tools.tool_get_employee_attendance_summary(auth_token=auth_token, employee_id=employee_id)


@mcp.tool()
def get_employee_timesheet_status(
    auth_token: str, employee_id: int | None = None, work_date: str | None = None
) -> str:
    """HR/Admin only: Retrieve daily timesheet statuses for employees."""
    return tools.tool_get_employee_timesheet_status(
        auth_token=auth_token, employee_id=employee_id, work_date=work_date
    )


@mcp.tool()
def get_pending_timesheet_reviews(auth_token: str) -> str:
    """HR/Admin only: List all submitted daily timesheets awaiting review."""
    return tools.tool_get_pending_timesheet_reviews(auth_token=auth_token)


async def discover_mcp_tools() -> list[dict[str, str]]:
    """Connect to the FastMCP server via MCP Client and discover registered tools."""
    async with Client(mcp) as client:
        discovered = await client.list_tools()
        return [
            {"name": t.name, "description": t.description or ""}
            for t in discovered
        ]


async def call_mcp_tool(tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """Execute a tool on the FastMCP server through the MCP Client."""
    async with Client(mcp) as client:
        result = await client.call_tool(tool_name, arguments)
        if getattr(result, "is_error", False):
            raise RuntimeError(f"MCP tool '{tool_name}' returned an error.")
        text_parts = [
            getattr(block, "text", str(block))
            for block in (result.content or [])
        ]
        raw_text = "\n".join(text_parts).strip()
        try:
            return json.loads(raw_text)
        except json.JSONDecodeError:
            return {"raw": raw_text}


if __name__ == "__main__":
    mcp.run()
