from datetime import datetime, timezone
from enum import Enum

from sqlalchemy import JSON, DateTime, Enum as SQLEnum, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class AIQuizDraftStatus(str, Enum):
    """Review lifecycle for AI-generated quiz drafts."""

    PENDING = "Pending"
    APPROVED = "Approved"
    REJECTED = "Rejected"


class AIQuizDraft(Base):
    """Stores AI-generated quiz questions as a draft awaiting HR/Admin approval."""

    __tablename__ = "ai_quiz_drafts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    module_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("learning_modules.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_by: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)
    question_count: Mapped[int] = mapped_column(Integer, nullable=False)
    questions_json: Mapped[list[dict]] = mapped_column(JSON, default=list, nullable=False)
    status: Mapped[AIQuizDraftStatus] = mapped_column(
        SQLEnum(AIQuizDraftStatus, values_callable=lambda s: [item.value for item in s]),
        default=AIQuizDraftStatus.PENDING,
        nullable=False,
        index=True,
    )
    review_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_by: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, server_default=func.now(), nullable=False
    )
