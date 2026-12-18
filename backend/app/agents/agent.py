from dataclasses import dataclass
import time
from typing import Any

from app.agents.graph import build_agent_graph
from app.agents.guardrails import sanitize_tool_result
from app.agents.memory import ConversationMemoryStore, memory_store
from app.agents.tool_registry import discover_permitted_tools
from app.ai.llm.groq_client import GroqService
from app.ai.telemetry import telemetry_collector
from app.mcp.schemas import ToolMetadata
from app.models.user import User


@dataclass
class AgentChatResult:
    session_id: str
    response: str
    selected_tool: str | None
    tool_result: dict[str, Any] | None
    confirmation_required: bool
    blocked_reason: str | None
    used_fallback: bool


class SeaGuideAgent:
    """High-level LangGraph + FastMCP agent facade for SeaGuide."""

    def __init__(
        self,
        llm_service: GroqService | None = None,
        memory: ConversationMemoryStore | None = None,
    ) -> None:
        self.llm_service = llm_service or GroqService()
        self.memory = memory or memory_store
        self._graph = build_agent_graph(llm_service=self.llm_service)

    async def list_available_tools(self, user: User) -> list[ToolMetadata]:
        return await discover_permitted_tools(user.role.value)

    async def chat(
        self,
        user: User,
        auth_token: str,
        message: str,
        session_id: str = "default",
        confirmed: bool = False,
        history_override: list[dict[str, str]] | None = None,
    ) -> AgentChatResult:
        history = (
            list(history_override)
            if history_override is not None
            else self.memory.get_history(user.id, session_id)
        )
        initial_state = {
            "user_id": user.id,
            "user_role": user.role.value,
            "user_name": user.full_name,
            "auth_token": auth_token,
            "session_id": session_id,
            "user_message": message,
            "history": history,
            "confirmed": confirmed,
        }
        t0 = time.perf_counter()
        final_state = await self._graph.ainvoke(initial_state)
        telemetry_collector.record_agent_total_ms((time.perf_counter() - t0) * 1000.0)
        if final_state.get("used_fallback"):
            telemetry_collector.record_fallback()
        reply = final_state.get("final_response", "No response generated.")

        if not final_state.get("blocked_reason"):
            self.memory.append_turn(user.id, session_id, message, reply)

        blocked = final_state.get("blocked_reason")
        needs_confirm = bool(final_state.get("confirmation_required", False))
        has_error = bool(final_state.get("error"))
        safe_tool_result = (
            None
            if (blocked or needs_confirm or has_error)
            else sanitize_tool_result(final_state.get("tool_result"))
        )

        return AgentChatResult(
            session_id=session_id,
            response=reply,
            selected_tool=final_state.get("selected_tool"),
            tool_result=safe_tool_result,
            confirmation_required=needs_confirm,
            blocked_reason=blocked,
            used_fallback=bool(final_state.get("used_fallback", False)),
        )
