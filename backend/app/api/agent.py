from datetime import datetime
from functools import lru_cache
from typing import Any

from fastapi import APIRouter, Depends, Query, Request, Response, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.agents.agent import SeaGuideAgent
from app.agents.conversations import (
    build_langgraph_history,
    create_conversation,
    delete_conversation,
    get_owned_conversation,
    list_conversations,
    persist_chat_turn,
)
from app.ai.llm.groq_client import GroqService
from app.core.config import get_settings
from app.db.session import get_db
from app.mcp.schemas import ToolMetadata
from app.mcp.server import discover_mcp_tools
from app.models.user import User
from app.modules.auth.dependencies import (
    ACCESS_COOKIE_NAME,
    get_current_user,
    oauth2_scheme,
    verify_csrf_for_cookie_auth,
)

router = APIRouter(prefix="/api/agent", tags=["AI Agent & MCP"])


@lru_cache
def get_agent() -> SeaGuideAgent:
    return SeaGuideAgent()


class AgentChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1500)
    session_id: str = Field(default="default", min_length=1, max_length=100)
    conversation_id: int | None = None
    confirmed: bool = False


class AgentChatResponse(BaseModel):
    session_id: str
    conversation_id: int | None = None
    conversation_title: str | None = None
    response: str
    selected_tool: str | None = None
    tool_result: dict[str, Any] | None = None
    confirmation_required: bool = False
    blocked_reason: str | None = None
    used_fallback: bool = False


class AgentConversationCreateRequest(BaseModel):
    title: str | None = Field(default=None, max_length=120)


class AgentConversationSummaryResponse(BaseModel):
    id: int
    title: str
    session_id: str
    created_at: datetime
    updated_at: datetime
    message_count: int = 0
    last_message_preview: str | None = None


class AgentConversationListResponse(BaseModel):
    items: list[AgentConversationSummaryResponse]
    total: int
    limit: int
    offset: int


class AgentMessageResponse(BaseModel):
    id: int
    role: str
    content: str
    message_type: str
    tool_name: str | None = None
    tool_result: dict[str, Any] | None = None
    confirmation_required: bool = False
    used_fallback: bool = False
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AgentConversationDetailResponse(BaseModel):
    id: int
    title: str
    session_id: str
    created_at: datetime
    updated_at: datetime
    messages: list[AgentMessageResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


@router.get("/health")
async def agent_health() -> dict[str, Any]:
    settings = get_settings()
    discovered = await discover_mcp_tools()
    return {
        "status": "ok",
        "groq_configured": GroqService().is_configured(),
        "groq_model": settings.groq_model,
        "mcp_server": "SeaGuide-MCP",
        "mcp_tools_count": len(discovered),
    }


@router.get("/tools", response_model=list[ToolMetadata])
async def list_agent_tools(
    current_user: User = Depends(get_current_user),
) -> list[ToolMetadata]:
    return await get_agent().list_available_tools(current_user)


@router.post(
    "/conversations",
    response_model=AgentConversationSummaryResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_agent_conversation(
    payload: AgentConversationCreateRequest = AgentConversationCreateRequest(),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: None = Depends(verify_csrf_for_cookie_auth),
) -> AgentConversationSummaryResponse:
    conv = create_conversation(db, current_user.id, title=payload.title)
    return AgentConversationSummaryResponse(
        id=conv.id,
        title=conv.title,
        session_id=conv.session_id,
        created_at=conv.created_at,
        updated_at=conv.updated_at,
        message_count=0,
        last_message_preview=None,
    )


@router.get("/conversations", response_model=AgentConversationListResponse)
def list_agent_conversations(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AgentConversationListResponse:
    items, total = list_conversations(db, current_user.id, limit=limit, offset=offset)
    return AgentConversationListResponse(
        items=[AgentConversationSummaryResponse(**item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/conversations/{conversation_id}", response_model=AgentConversationDetailResponse)
def get_agent_conversation(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AgentConversationDetailResponse:
    conv = get_owned_conversation(db, conversation_id, current_user.id, load_messages=True)
    return AgentConversationDetailResponse.model_validate(conv)


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_agent_conversation(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: None = Depends(verify_csrf_for_cookie_auth),
) -> Response:
    delete_conversation(db, conversation_id, current_user.id, get_agent().memory)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/chat", response_model=AgentChatResponse)
async def chat_with_agent(
    payload: AgentChatRequest,
    request: Request,
    db: Session = Depends(get_db),
    bearer_token: str | None = Depends(oauth2_scheme),
    current_user: User = Depends(get_current_user),
    _: None = Depends(verify_csrf_for_cookie_auth),
) -> AgentChatResponse:
    auth_token = bearer_token or request.cookies.get(ACCESS_COOKIE_NAME) or ""
    agent = get_agent()

    conv = None
    active_session_id = payload.session_id
    history_override = None
    if payload.conversation_id is not None:
        conv = get_owned_conversation(
            db,
            payload.conversation_id,
            current_user.id,
            load_messages=True,
        )
        active_session_id = conv.session_id
        history_override = build_langgraph_history(conv)

    result = await agent.chat(
        user=current_user,
        auth_token=auth_token,
        message=payload.message,
        session_id=active_session_id,
        confirmed=payload.confirmed,
        history_override=history_override,
    )

    if conv is not None:
        persist_chat_turn(
            db,
            conv,
            current_user.id,
            payload.message,
            assistant_response=result.response,
            selected_tool=result.selected_tool,
            tool_result=result.tool_result,
            confirmation_required=result.confirmation_required,
            blocked_reason=result.blocked_reason,
            used_fallback=result.used_fallback,
        )

    return AgentChatResponse(
        session_id=result.session_id,
        conversation_id=conv.id if conv is not None else None,
        conversation_title=conv.title if conv is not None else None,
        response=result.response,
        selected_tool=result.selected_tool,
        tool_result=result.tool_result,
        confirmation_required=result.confirmation_required,
        blocked_reason=result.blocked_reason,
        used_fallback=result.used_fallback,
    )
