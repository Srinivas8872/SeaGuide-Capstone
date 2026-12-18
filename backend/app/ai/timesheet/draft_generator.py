from dataclasses import dataclass
from datetime import date, datetime
import json
from typing import Protocol

from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.ai.llm.groq_client import AIServiceUnavailableError, GroqService, LLMResponseError
from app.ai.security.guardrails import sanitize_untrusted_text
from app.modules.attendance.models import WorkSession, WorkSessionStatus
from app.modules.attendance.service import _ensure_utc, _get_display_tz
from app.modules.learning.models import LearningModule, LearningProgress, Quiz, QuizAttempt
from app.modules.timesheets.schemas import AIDraftSuggestionItem


@dataclass
class DraftGenerationResult:
    ai_provider_configured: bool
    generator_mode: str
    available_sources: list[str]
    missing_sources: list[str]
    notes: list[str]
    suggestions: list[AIDraftSuggestionItem]


class TimesheetDraftGenerator(Protocol):
    """Service interface for AI-assisted daily timesheet draft generation."""

    def generate_daily_draft(
        self,
        db: Session,
        employee_id: int,
        work_date: date,
    ) -> DraftGenerationResult: ...


class _LLMDraftItem(BaseModel):
    module_or_project: str = Field(..., min_length=1, max_length=150)
    task_title: str = Field(..., min_length=2, max_length=200)
    task_description: str = Field(..., min_length=2, max_length=1000)


class _LLMDraftPayload(BaseModel):
    entries: list[_LLMDraftItem] = Field(default_factory=list)


TIMESHEET_DRAFT_SYSTEM_PROMPT = (
    "You are an assistant that converts an employee's recorded SeaGuide activities into concise, "
    "professional daily timesheet task descriptions. "
    "Use ONLY the recorded activities provided. "
    "NEVER invent new tasks, modules, or working durations. "
    "Return ONLY valid JSON with key 'entries': an array of objects with "
    "'module_or_project', 'task_title', and 'task_description'."
)


def _to_local_date(dt: datetime | None) -> date | None:
    if dt is None:
        return None
    return _ensure_utc(dt).astimezone(_get_display_tz()).date()


class StructuredActivityDraftGenerator:
    """
    AI-assisted daily timesheet draft generator.

    1. Collects real SeaGuide records (Attendance + LearningProgress + QuizAttempts).
    2. When Groq is configured and real activity records exist, refines task titles and
       descriptions using GroqService while preserving 0m uncertain durations.
    3. Safely falls back to structured activity descriptions if Groq is unconfigured or fails.
    4. Never fabricates tasks or allocates attendance hours to tasks without evidence.
    """

    def __init__(self, llm_service: GroqService | None = None) -> None:
        self.llm_service = llm_service or GroqService()

    def generate_daily_draft(
        self,
        db: Session,
        employee_id: int,
        work_date: date,
    ) -> DraftGenerationResult:
        available_sources: list[str] = []
        missing_sources: list[str] = [
            "Project/Task work-event logs (not yet implemented in SeaGuide)",
        ]
        notes: list[str] = []
        suggestions: list[AIDraftSuggestionItem] = []

        # 1. Inspect Phase 5B Attendance records (informational context only; never auto-allocated)
        sessions = db.execute(
            select(WorkSession).where(
                WorkSession.employee_id == employee_id,
                WorkSession.work_date == work_date,
            )
        ).scalars().all()

        completed_minutes = sum(
            s.actual_work_seconds // 60
            for s in sessions
            if s.status == WorkSessionStatus.COMPLETED
        )
        if sessions:
            available_sources.append("Phase 5B Attendance & Break Records")
            notes.append(
                f"Attendance on {work_date}: {len(sessions)} session(s), "
                f"{completed_minutes} verified working minute(s) from completed sessions."
            )
        else:
            notes.append(f"No attendance work sessions recorded for {work_date}.")

        # 2. Inspect Phase 5A Learning activities on work_date
        progress_rows = db.execute(
            select(LearningProgress, LearningModule)
            .join(LearningModule, LearningProgress.module_id == LearningModule.id)
            .where(LearningProgress.employee_id == employee_id)
        ).all()

        learning_found = False
        for progress, module in progress_rows:
            actions: list[str] = []
            if _to_local_date(progress.theory_completed_at) == work_date:
                actions.append("Completed Theory stage")
            if _to_local_date(progress.hands_on_completed_at) == work_date:
                actions.append("Completed Hands-on activity")
            if _to_local_date(progress.completed_at) == work_date:
                actions.append("Completed module")

            if actions:
                learning_found = True
                suggestions.append(
                    AIDraftSuggestionItem(
                        module_or_project=f"Learning: {module.title}",
                        task_title=f"{module.title} – Learning Progress",
                        task_description="; ".join(actions) + ".",
                        minutes_spent=0,
                        duration_uncertain=True,
                        source="learning_progress",
                    )
                )

        quiz_attempts = db.execute(
            select(QuizAttempt)
            .options(selectinload(QuizAttempt.quiz).selectinload(Quiz.module))
            .where(QuizAttempt.employee_id == employee_id)
        ).scalars().all()

        for attempt in quiz_attempts:
            if _to_local_date(attempt.submitted_at) == work_date:
                learning_found = True
                module_title = attempt.quiz.module.title if attempt.quiz and attempt.quiz.module else "Learning"
                status_text = "Passed" if attempt.passed else "Attempted"
                suggestions.append(
                    AIDraftSuggestionItem(
                        module_or_project=f"Learning: {module_title}",
                        task_title=f"{module_title} – Quiz {status_text}",
                        task_description=(
                            f"{status_text} assessment quiz with score {attempt.score}% "
                            f"({attempt.correct_count}/{attempt.total_questions} correct)."
                        ),
                        minutes_spent=0,
                        duration_uncertain=True,
                        source="quiz_attempt",
                    )
                )

        if learning_found:
            available_sources.append("Phase 5A Learning Progress & Quiz Attempts")
        else:
            notes.append(
                "No learning or task-event activities were recorded for this date; "
                "no synthetic entries were generated. Please add your work entries manually."
            )

        ai_configured = self.llm_service.is_configured()
        generator_mode = "groq_ai_assisted" if ai_configured else "structured_fallback"

        if not ai_configured:
            missing_sources.append("Groq API key not configured (using structured fallback)")
        elif suggestions:
            # Polish real activity descriptions using Groq while keeping 0m uncertain durations
            raw_activities = [
                {
                    "module_or_project": s.module_or_project,
                    "task_title": s.task_title,
                    "task_description": s.task_description,
                }
                for s in suggestions
            ]
            user_prompt = (
                f"Working Date: {work_date.isoformat()}\n"
                f"Recorded Activities:\n{sanitize_untrusted_text(json.dumps(raw_activities), 3000)}"
            )
            try:
                raw_out = self.llm_service.chat_completion(
                    system_prompt=TIMESHEET_DRAFT_SYSTEM_PROMPT,
                    user_prompt=user_prompt,
                    temperature=0.1,
                    json_mode=True,
                )
                validated = _LLMDraftPayload.model_validate(json.loads(raw_out))
                if len(validated.entries) == len(suggestions):
                    for orig, polished in zip(suggestions, validated.entries):
                        orig.module_or_project = polished.module_or_project
                        orig.task_title = polished.task_title
                        orig.task_description = polished.task_description
                    notes.append("Task descriptions were refined by Groq from recorded activities.")
            except (AIServiceUnavailableError, LLMResponseError, json.JSONDecodeError, ValidationError):
                generator_mode = "structured_fallback"
                notes.append("Groq refinement unavailable; used structured activity descriptions.")

        if suggestions:
            notes.append(
                "Suggested entries have 0m duration because exact task durations "
                "are not tracked; please confirm and enter actual time spent."
            )

        return DraftGenerationResult(
            ai_provider_configured=ai_configured,
            generator_mode=generator_mode,
            available_sources=available_sources,
            missing_sources=missing_sources,
            notes=notes,
            suggestions=suggestions,
        )
