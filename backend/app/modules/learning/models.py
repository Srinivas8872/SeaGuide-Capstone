from datetime import datetime, timezone
from enum import Enum

from sqlalchemy import (
    JSON,
    Boolean,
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


class StageType(str, Enum):
    """Sequential learning stages before the quiz."""

    THEORY = "theory"
    HANDS_ON = "hands_on"


class LearningModule(Base):
    """A structured onboarding/learning module created by HR/Admin."""

    __tablename__ = "learning_modules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    learning_objectives: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    passing_score: Mapped[int] = mapped_column(Integer, default=70, nullable=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_public_to_all: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_by: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, server_default=func.now(), nullable=False
    )

    stages: Mapped[list["LearningStage"]] = relationship(
        "LearningStage",
        back_populates="module",
        order_by="LearningStage.order_index",
        cascade="all, delete-orphan",
    )
    quiz: Mapped["Quiz | None"] = relationship(
        "Quiz",
        back_populates="module",
        uselist=False,
        cascade="all, delete-orphan",
    )
    assignments: Mapped[list["ModuleAssignment"]] = relationship(
        "ModuleAssignment",
        back_populates="module",
        cascade="all, delete-orphan",
    )
    progress_records: Mapped[list["LearningProgress"]] = relationship(
        "LearningProgress",
        back_populates="module",
        cascade="all, delete-orphan",
    )


class LearningStage(Base):
    """Theory or Hands-on stage content belonging to a LearningModule."""

    __tablename__ = "learning_stages"
    __table_args__ = (
        UniqueConstraint("module_id", "stage_type", name="uq_learning_stage_module_type"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    module_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("learning_modules.id", ondelete="CASCADE"), nullable=False, index=True
    )
    stage_type: Mapped[StageType] = mapped_column(
        SQLEnum(StageType, values_callable=lambda s: [item.value for item in s]),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, server_default=func.now(), nullable=False
    )

    module: Mapped["LearningModule"] = relationship("LearningModule", back_populates="stages")


class ModuleAssignment(Base):
    """Assigns a LearningModule to a specific employee User."""

    __tablename__ = "module_assignments"
    __table_args__ = (
        UniqueConstraint("module_id", "employee_id", name="uq_module_assignment_module_employee"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    module_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("learning_modules.id", ondelete="CASCADE"), nullable=False, index=True
    )
    employee_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    assigned_by: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, server_default=func.now(), nullable=False
    )

    module: Mapped["LearningModule"] = relationship("LearningModule", back_populates="assignments")


class LearningProgress(Base):
    """Tracks an employee's sequential progress and completion for a LearningModule."""

    __tablename__ = "learning_progress"
    __table_args__ = (
        UniqueConstraint("module_id", "employee_id", name="uq_learning_progress_module_employee"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    module_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("learning_modules.id", ondelete="CASCADE"), nullable=False, index=True
    )
    employee_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    theory_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    theory_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    hands_on_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    hands_on_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    quiz_passed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    best_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, server_default=func.now(), nullable=False
    )

    module: Mapped["LearningModule"] = relationship("LearningModule", back_populates="progress_records")


class Quiz(Base):
    """Assessment quiz attached to a LearningModule."""

    __tablename__ = "quizzes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    module_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("learning_modules.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    allow_retakes: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, server_default=func.now(), nullable=False
    )

    module: Mapped["LearningModule"] = relationship("LearningModule", back_populates="quiz")
    questions: Mapped[list["QuizQuestion"]] = relationship(
        "QuizQuestion",
        back_populates="quiz",
        order_by="QuizQuestion.order_index",
        cascade="all, delete-orphan",
    )
    attempts: Mapped[list["QuizAttempt"]] = relationship(
        "QuizAttempt",
        back_populates="quiz",
        order_by="QuizAttempt.submitted_at.desc()",
        cascade="all, delete-orphan",
    )


class QuizQuestion(Base):
    """A multiple-choice question within a Quiz."""

    __tablename__ = "quiz_questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    quiz_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("quizzes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    order_index: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    quiz: Mapped["Quiz"] = relationship("Quiz", back_populates="questions")
    options: Mapped[list["QuizOption"]] = relationship(
        "QuizOption",
        back_populates="question",
        order_by="QuizOption.id",
        cascade="all, delete-orphan",
    )


class QuizOption(Base):
    """An answer option for a QuizQuestion."""

    __tablename__ = "quiz_options"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    question_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("quiz_questions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    option_text: Mapped[str] = mapped_column(String(500), nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    question: Mapped["QuizQuestion"] = relationship("QuizQuestion", back_populates="options")


class QuizAttempt(Base):
    """Stores an employee's quiz attempt and backend-computed score."""

    __tablename__ = "quiz_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    quiz_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("quizzes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    employee_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    correct_count: Mapped[int] = mapped_column(Integer, nullable=False)
    total_questions: Mapped[int] = mapped_column(Integer, nullable=False)
    passed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, server_default=func.now(), nullable=False
    )

    quiz: Mapped["Quiz"] = relationship("Quiz", back_populates="attempts")
    answers: Mapped[list["QuizAnswer"]] = relationship(
        "QuizAnswer",
        back_populates="attempt",
        cascade="all, delete-orphan",
    )


class QuizAnswer(Base):
    """Stores an individual selected answer within a QuizAttempt."""

    __tablename__ = "quiz_answers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    attempt_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("quiz_attempts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    question_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("quiz_questions.id", ondelete="CASCADE"), nullable=False
    )
    selected_option_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("quiz_options.id", ondelete="CASCADE"), nullable=False
    )
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)

    attempt: Mapped["QuizAttempt"] = relationship("QuizAttempt", back_populates="answers")
