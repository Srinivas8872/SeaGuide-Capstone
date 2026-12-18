from datetime import datetime, timezone
from typing import Any
import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.agents.guardrails import sanitize_tool_result
from app.agents.memory import ConversationMemoryStore
from app.agents.models import AgentConversation, AgentMessage
from app.ai.security.guardrails import redact_sensitive_text

DEFAULT_CONVERSATION_TITLE = "New Conversation"
_SENSITIVE_FIELD_NAMES = {
    "password",
    "hashed_password",
    "secret",
    "secret_key",
    "api_key",
    "groq_api_key",
    "token",
    "access_token",
    "auth_token",
    "authorization",
    "cookie",
    "jwt",
}


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def normalize_title(raw_title: str | None) -> str:
    cleaned = " ".join((raw_title or "").split()).strip()
    if not cleaned:
        return DEFAULT_CONVERSATION_TITLE
    return cleaned[:120]


def derive_conversation_title(first_message: str) -> str:
    cleaned = " ".join(redact_sensitive_text(first_message or "").split()).strip()
    if not cleaned:
        return DEFAULT_CONVERSATION_TITLE
    if len(cleaned) <= 60:
        return cleaned
    return cleaned[:57].rstrip() + "..."


def _redact_recursive(value: Any) -> Any:
    if isinstance(value, dict):
        cleaned: dict[str, Any] = {}
        for k, v in value.items():
            key_str = str(k)
            if key_str.lower() in _SENSITIVE_FIELD_NAMES:
                cleaned[key_str] = "[REDACTED]"
            else:
                cleaned[key_str] = _redact_recursive(v)
        return cleaned
    if isinstance(value, list):
        return [_redact_recursive(item) for item in value]
    if isinstance(value, str):
        return redact_sensitive_text(value)
    return value


def sanitize_persisted_tool_result(tool_result: dict[str, Any] | None) -> dict[str, Any] | None:
    sanitized = sanitize_tool_result(tool_result)
    if sanitized is None:
        return None
    redacted = _redact_recursive(sanitized)
    return redacted if isinstance(redacted, dict) else None


def create_conversation(
    db: Session,
    user_id: int,
    title: str | None = None,
) -> AgentConversation:
    conv = AgentConversation(
        user_id=user_id,
        title=normalize_title(title),
        session_id=f"conv-{uuid.uuid4().hex[:16]}",
    )
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return conv


def get_owned_conversation(
    db: Session,
    conversation_id: int,
    user_id: int,
    *,
    load_messages: bool = False,
) -> AgentConversation:
    if conversation_id < 1:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found.",
        )
    stmt = select(AgentConversation).where(
        AgentConversation.id == conversation_id,
        AgentConversation.user_id == user_id,
    )
    if load_messages:
        stmt = stmt.options(selectinload(AgentConversation.messages))
    conv = db.execute(stmt).scalar_one_or_none()
    if conv is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found.",
        )
    return conv


def list_conversations(
    db: Session,
    user_id: int,
    *,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[dict[str, Any]], int]:
    total = int(
        db.execute(
            select(func.count(AgentConversation.id)).where(AgentConversation.user_id == user_id)
        ).scalar_one()
    )
    convs = (
        db.execute(
            select(AgentConversation)
            .where(AgentConversation.user_id == user_id)
            .options(selectinload(AgentConversation.messages))
            .order_by(AgentConversation.updated_at.desc(), AgentConversation.id.desc())
            .offset(offset)
            .limit(limit)
        )
        .scalars()
        .all()
    )
    items: list[dict[str, Any]] = []
    for c in convs:
        last_msg = c.messages[-1] if c.messages else None
        preview = None
        if last_msg is not None:
            compact = " ".join(last_msg.content.split())
            preview = compact[:100] + ("..." if len(compact) > 100 else "")
        items.append(
            {
                "id": c.id,
                "title": c.title,
                "session_id": c.session_id,
                "created_at": c.created_at,
                "updated_at": c.updated_at,
                "message_count": len(c.messages),
                "last_message_preview": preview,
            }
        )
    return items, total


def build_langgraph_history(conv: AgentConversation, max_turns: int = 10) -> list[dict[str, str]]:
    history = [
        {"role": msg.role, "content": msg.content}
        for msg in conv.messages
        if msg.role in ("user", "assistant") and msg.message_type != "blocked"
    ]
    return history[-(max_turns * 2) :]


def persist_chat_turn(
    db: Session,
    conv: AgentConversation,
    user_id: int,
    user_message: str,
    *,
    assistant_response: str,
    selected_tool: str | None,
    tool_result: dict[str, Any] | None,
    confirmation_required: bool,
    blocked_reason: str | None,
    used_fallback: bool,
) -> None:
    safe_user_text = redact_sensitive_text(user_message)
    safe_assistant_text = redact_sensitive_text(assistant_response)
    msg_type = "blocked" if blocked_reason else ("confirmation" if confirmation_required else "text")
    safe_tool_result = (
        None
        if (blocked_reason or confirmation_required)
        else sanitize_persisted_tool_result(tool_result)
    )

    db.add(
        AgentMessage(
            conversation_id=conv.id,
            user_id=user_id,
            role="user",
            content=safe_user_text,
            message_type="text",
        )
    )
    db.add(
        AgentMessage(
            conversation_id=conv.id,
            user_id=user_id,
            role="assistant",
            content=safe_assistant_text,
            message_type=msg_type,
            tool_name=selected_tool,
            tool_result=safe_tool_result,
            confirmation_required=confirmation_required,
            used_fallback=used_fallback,
        )
    )

    if conv.title == DEFAULT_CONVERSATION_TITLE and not blocked_reason:
        conv.title = derive_conversation_title(safe_user_text)
    conv.updated_at = _utcnow()
    db.commit()
    db.refresh(conv)


def delete_conversation(
    db: Session,
    conversation_id: int,
    user_id: int,
    memory: ConversationMemoryStore,
) -> None:
    conv = get_owned_conversation(db, conversation_id, user_id, load_messages=False)
    memory.clear(user_id, conv.session_id)
    db.delete(conv)
    db.commit()
