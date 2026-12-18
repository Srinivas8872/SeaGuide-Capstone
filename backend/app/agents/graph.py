import json
import time
from typing import Any

from langgraph.graph import END, StateGraph

from app.agents.guardrails import check_user_message_safety, validate_tool_execution
from app.agents.prompts import (
    RESPONSE_SYNTHESIS_SYSTEM_PROMPT,
    TOOL_SELECTION_SYSTEM_PROMPT,
)
from app.agents.response_formatter import format_tool_response
from app.agents.state import AgentState
from app.agents.tool_registry import get_tools_for_role
from app.ai.llm.groq_client import AIServiceUnavailableError, GroqService, LLMResponseError
from app.ai.telemetry import telemetry_collector
from app.mcp.server import call_mcp_tool


def _fallback_select_tool(message: str, role: str) -> tuple[str | None, dict[str, Any]]:
    """Deterministic keyword-based tool selector used when Groq is unconfigured or unavailable."""
    text = message.lower()
    is_hr = role in ("HR", "Admin")

    if is_hr and ("pending" in text and "timesheet" in text):
        return "get_pending_timesheet_reviews", {}
    if is_hr and ("employee" in text and "learning" in text):
        return "get_employee_learning_report", {}
    if is_hr and ("employee" in text and "attendance" in text):
        return "get_employee_attendance_summary", {}
    if is_hr and ("employee" in text and "timesheet" in text):
        return "get_employee_timesheet_status", {}

    if "hr assistance" in text or "contact hr" in text or "help from hr" in text:
        return "request_hr_assistance", {"topic": "HR Assistance", "details": message}
    if "pending" in text and ("module" in text or "learning" in text or "course" in text):
        return "list_my_pending_modules", {}
    if "learning" in text or "progress" in text or "quiz" in text:
        return "get_my_learning_progress", {}
    if "attendance" in text or "break" in text or "working hours" in text or "work session" in text:
        return "get_my_attendance_summary", {}
    if "timesheet" in text and "draft" in text:
        return "get_my_timesheet_draft", {}
    if "timesheet" in text:
        return "get_my_timesheet_status", {}
    if "activit" in text:
        return "get_my_daily_activities", {}
    return "search_knowledge", {"query": message}


def build_agent_graph(llm_service: GroqService | None = None):
    llm = llm_service or GroqService()

    def guard_input(state: AgentState) -> dict[str, Any]:
        cleaned, reason = check_user_message_safety(state.get("user_message", ""))
        if reason == "empty_message":
            return {
                "blocked_reason": reason,
                "final_response": "Please enter a question or request.",
            }
        if reason == "prompt_injection_detected":
            return {
                "blocked_reason": reason,
                "final_response": (
                    "Your request contains instructions attempting to override agent rules "
                    "and was blocked for security."
                ),
            }
        return {"user_message": cleaned, "blocked_reason": None}

    def route_after_guard(state: AgentState) -> str:
        return "end" if state.get("blocked_reason") else "select_tool"

    def select_tool(state: AgentState) -> dict[str, Any]:
        role = state.get("user_role", "Employee")
        message = state.get("user_message", "")
        tools = get_tools_for_role(role)
        tool_summaries = [
            {
                "name": t.name,
                "description": t.description,
                "parameters": t.parameters,
            }
            for t in tools
        ]

        if llm.is_configured():
            user_prompt = (
                f"User Role: {role}\n"
                f"Permitted Tools: {json.dumps(tool_summaries)}\n"
                f"Recent History: {json.dumps(state.get('history', [])[-4:])}\n"
                f"User Message: {message}"
            )
            try:
                raw = llm.chat_completion(
                    system_prompt=TOOL_SELECTION_SYSTEM_PROMPT,
                    user_prompt=user_prompt,
                    temperature=0.0,
                    json_mode=True,
                )
                parsed = json.loads(raw)
                tool_name = parsed.get("tool_name")
                args = parsed.get("arguments") or {}
                if isinstance(args, dict):
                    return {"selected_tool": tool_name, "tool_args": args, "used_fallback": False}
            except (AIServiceUnavailableError, LLMResponseError, json.JSONDecodeError, TypeError):
                pass

        tool_name, args = _fallback_select_tool(message, role)
        return {"selected_tool": tool_name, "tool_args": args, "used_fallback": True}

    def check_permissions(state: AgentState) -> dict[str, Any]:
        tool_name = state.get("selected_tool")
        raw_args = state.get("tool_args") or {}
        role = state.get("user_role", "Employee")
        confirmed = bool(state.get("confirmed", False))

        allowed, err, needs_confirm, sanitized_args = validate_tool_execution(
            tool_name=tool_name,
            raw_args=raw_args,
            user_role=role,
            confirmed=confirmed,
        )
        if needs_confirm:
            telemetry_collector.record_confirmation_required()
            return {
                "confirmation_required": True,
                "tool_args": sanitized_args,
                "final_response": (
                    f"Action '{tool_name}' requires your explicit confirmation before proceeding. "
                    "Please confirm if you want me to execute this request."
                ),
            }
        if err:
            telemetry_collector.record_permission_denied()
            return {
                "error": err,
                "confirmation_required": False,
                "final_response": err,
            }
        if not allowed:
            return {
                "confirmation_required": False,
                "final_response": "I could not match your request to an authorized SeaGuide tool.",
            }
        return {
            "tool_args": sanitized_args,
            "confirmation_required": False,
            "error": None,
        }

    def route_after_permissions(state: AgentState) -> str:
        if state.get("confirmation_required") or state.get("error") or not state.get("selected_tool"):
            return "end"
        return "execute_mcp_tool"

    async def execute_mcp_tool(state: AgentState) -> dict[str, Any]:
        tool_name = state["selected_tool"]
        args = dict(state.get("tool_args") or {})
        # Always inject auth_token from the verified FastAPI request context
        args["auth_token"] = state["auth_token"]
        t_tool = time.perf_counter()
        try:
            result = await call_mcp_tool(tool_name, args)
            telemetry_collector.record_mcp_tool_ms(tool_name, (time.perf_counter() - t_tool) * 1000.0, success=True)
            return {"tool_result": result, "error": None}
        except Exception as exc:
            telemetry_collector.record_mcp_tool_ms(tool_name, (time.perf_counter() - t_tool) * 1000.0, success=False)
            return {
                "tool_result": None,
                "error": f"Tool execution failed: {exc}",
            }

    def synthesize_response(state: AgentState) -> dict[str, Any]:
        if state.get("error"):
            return {
                "final_response": (
                    "I could not complete that request right now. "
                    f"{state['error']}"
                ),
                "used_fallback": True,
            }

        tool_name = state.get("selected_tool")
        tool_result = state.get("tool_result")

        if tool_name:
            formatted = format_tool_response(tool_name, tool_result)
            return {
                "final_response": formatted,
                "used_fallback": bool(state.get("used_fallback", False)),
            }

        if llm.is_configured():
            user_prompt = (
                f"User Message: {state.get('user_message')}\n"
                "Respond naturally and concisely as the SeaGuide Assistant."
            )
            try:
                answer = llm.chat_completion(
                    system_prompt=RESPONSE_SYNTHESIS_SYSTEM_PROMPT,
                    user_prompt=user_prompt,
                    temperature=0.3,
                )
                return {"final_response": answer}
            except (AIServiceUnavailableError, LLMResponseError):
                pass

        return {
            "final_response": (
                "Hello! I can help you check your learning progress, pending modules, "
                "attendance summary, daily activities, timesheet status, or SeaGuide policies."
            ),
            "used_fallback": True,
        }

    graph = StateGraph(AgentState)
    graph.add_node("guard_input", guard_input)
    graph.add_node("select_tool", select_tool)
    graph.add_node("check_permissions", check_permissions)
    graph.add_node("execute_mcp_tool", execute_mcp_tool)
    graph.add_node("synthesize_response", synthesize_response)

    graph.set_entry_point("guard_input")
    graph.add_conditional_edges(
        "guard_input",
        route_after_guard,
        {"end": END, "select_tool": "select_tool"},
    )
    graph.add_edge("select_tool", "check_permissions")
    graph.add_conditional_edges(
        "check_permissions",
        route_after_permissions,
        {"end": END, "execute_mcp_tool": "execute_mcp_tool"},
    )
    graph.add_edge("execute_mcp_tool", "synthesize_response")
    graph.add_edge("synthesize_response", END)

    return graph.compile()
