from datetime import date, datetime, timezone
from enum import Enum

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class TimesheetStatus(str, Enum):
    """Lifecycle status of an employee daily timesheet."""

    DRAFT = "Draft"
    SUBMITTED = "Submitted"
    APPROVED = "Approved"
    REJECTED = "Rejected"


class DailyTimesheet(Base):
    """One daily timesheet per employee per working date."""

    __tablename__ = "daily_timesheets"
    __table_args__ = (
        UniqueConstraint("employee_id", "work_date", name="uq_daily_timesheet_employee_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    employee_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    work_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    total_minutes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[TimesheetStatus] = mapped_column(
        SQLEnum(TimesheetStatus, values_callable=lambda s: [item.value for item in s]),
        default=TimesheetStatus.DRAFT,
        nullable=False,
        index=True,
    )
    employee_comments: Mapped[str | None] = mapped_column(Text, nullable=True)
    hr_comments: Mapped[str | None] = mapped_column(Text, nullable=True)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reviewed_by: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, server_default=func.now(), nullable=False
    )

    entries: Mapped[list["TimesheetEntry"]] = relationship(
        "TimesheetEntry",
        back_populates="timesheet",
        order_by="TimesheetEntry.id.asc()",
        cascade="all, delete-orphan",
    )


class TimesheetEntry(Base):
    """A module/project work entry belonging to a DailyTimesheet (stored in integer minutes)."""

    __tablename__ = "timesheet_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    timesheet_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("daily_timesheets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    work_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    module_or_project: Mapped[str] = mapped_column(String(150), nullable=False)
    task_title: Mapped[str] = mapped_column(String(200), nullable=False)
    task_description: Mapped[str] = mapped_column(Text, nullable=False)
    minutes_spent: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_ai_suggested: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, server_default=func.now(), nullable=False
    )

    timesheet: Mapped["DailyTimesheet"] = relationship("DailyTimesheet", back_populates="entries")
