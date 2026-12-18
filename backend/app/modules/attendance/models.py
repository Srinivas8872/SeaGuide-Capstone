from datetime import date, datetime, timezone
from enum import Enum

from sqlalchemy import Date, DateTime, Enum as SQLEnum, ForeignKey, Integer, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class WorkSessionStatus(str, Enum):
    """Lifecycle status of an employee work session."""

    IN_PROGRESS = "In Progress"
    COMPLETED = "Completed"


class WorkSession(Base):
    """Tracks an explicit employee work session and backend-calculated durations."""

    __tablename__ = "work_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    employee_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    work_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    total_duration_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_break_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    actual_work_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[WorkSessionStatus] = mapped_column(
        SQLEnum(WorkSessionStatus, values_callable=lambda s: [item.value for item in s]),
        default=WorkSessionStatus.IN_PROGRESS,
        nullable=False,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, server_default=func.now(), nullable=False
    )

    breaks: Mapped[list["WorkBreak"]] = relationship(
        "WorkBreak",
        back_populates="work_session",
        order_by="WorkBreak.start_time.asc()",
        cascade="all, delete-orphan",
    )


class WorkBreak(Base):
    """Tracks an individual break within a WorkSession."""

    __tablename__ = "work_breaks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    work_session_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("work_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, server_default=func.now(), nullable=False
    )

    work_session: Mapped["WorkSession"] = relationship("WorkSession", back_populates="breaks")
