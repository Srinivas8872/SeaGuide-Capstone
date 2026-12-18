from typing import Any, TypedDict


class AgentState(TypedDict, total=False):
    user_id: int
    user_role: str
    user_name: str
    auth_token: str
    session_id: str
    user_message: str
    history: list[dict[str, str]]
    selected_tool: str | None
    tool_args: dict[str, Any]
    tool_result: dict[str, Any] | None
    confirmation_required: bool
    confirmed: bool
    final_response: str
    error: str | None
    blocked_reason: str | None
    used_fallback: bool
