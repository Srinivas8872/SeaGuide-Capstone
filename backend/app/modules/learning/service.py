from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.user import User, UserRole
from app.modules.learning.models import (
    LearningModule,
    LearningProgress,
    LearningStage,
    ModuleAssignment,
    Quiz,
    QuizAnswer,
    QuizAttempt,
    QuizOption,
    QuizQuestion,
    StageType,
)
from app.modules.learning.schemas import (
    EmployeeModuleSummaryResponse,
    EmployeeProgressOverviewResponse,
    EmployeeQuizOptionResponse,
    EmployeeQuizQuestionResponse,
    EmployeeQuizResponse,
    HRAttemptDetailResponse,
    HRAttemptSummaryResponse,
    HREmployeeModulePerformanceResponse,
    HREmployeeOptionResponse,
    HREmployeePerformanceResponse,
    HRModuleAttemptsResponse,
    HRModuleDetailResponse,
    HRModuleSummaryResponse,
    HRQuestionAnswerDetailResponse,
    HRReportItemResponse,
    LearningModuleCreate,
    LearningModuleUpdate,
    LearningStageResponse,
    ProgressSummaryResponse,
    QuizAnswerFeedback,
    QuizAttemptResultResponse,
    QuizCreate,
    QuizSubmissionRequest,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _build_quiz_from_schema(module: LearningModule, quiz_data: QuizCreate) -> Quiz:
    quiz = Quiz(
        module_id=module.id,
        title=quiz_data.title,
        allow_retakes=quiz_data.allow_retakes,
    )
    for idx, q_data in enumerate(quiz_data.questions, start=1):
        question = QuizQuestion(
            question_text=q_data.question_text,
            explanation=q_data.explanation,
            order_index=q_data.order_index or idx,
        )
        for opt_data in q_data.options:
            question.options.append(
                QuizOption(
                    option_text=opt_data.option_text,
                    is_correct=opt_data.is_correct,
                )
            )
        quiz.questions.append(question)
    return quiz


def _get_module_or_404(db: Session, module_id: int) -> LearningModule:
    stmt = (
        select(LearningModule)
        .options(
            selectinload(LearningModule.stages),
            selectinload(LearningModule.quiz)
            .selectinload(Quiz.questions)
            .selectinload(QuizQuestion.options),
        )
        .where(LearningModule.id == module_id)
    )
    module = db.execute(stmt).scalar_one_or_none()
    if module is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Learning module not found.",
        )
    return module


def _is_assigned_to_user(db: Session, module_id: int, user_id: int) -> bool:
    stmt = select(ModuleAssignment.id).where(
        ModuleAssignment.module_id == module_id,
        ModuleAssignment.employee_id == user_id,
    )
    return db.execute(stmt).scalar_one_or_none() is not None


def _ensure_module_access(db: Session, module_id: int, user: User) -> LearningModule:
    module = _get_module_or_404(db, module_id)
    if user.role in (UserRole.HR, UserRole.ADMIN):
        return module

    assigned = _is_assigned_to_user(db, module_id, user.id)
    if not module.is_published or (not assigned and not module.is_public_to_all):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this learning module.",
        )
    return module


def _get_or_create_progress(db: Session, module_id: int, employee_id: int) -> LearningProgress:
    stmt = select(LearningProgress).where(
        LearningProgress.module_id == module_id,
        LearningProgress.employee_id == employee_id,
    )
    progress = db.execute(stmt).scalar_one_or_none()
    if progress is None:
        progress = LearningProgress(module_id=module_id, employee_id=employee_id)
        db.add(progress)
        db.commit()
        db.refresh(progress)
    return progress


def create_module(db: Session, payload: LearningModuleCreate, creator_id: int) -> HRModuleDetailResponse:
    module = LearningModule(
        title=payload.title,
        description=payload.description,
        learning_objectives=payload.learning_objectives,
        passing_score=payload.passing_score,
        is_published=payload.is_published,
        is_public_to_all=payload.is_public_to_all,
        created_by=creator_id,
    )
    module.stages.append(
        LearningStage(
            stage_type=StageType.THEORY,
            title=payload.theory_title,
            content=payload.theory_content,
            order_index=1,
        )
    )
    module.stages.append(
        LearningStage(
            stage_type=StageType.HANDS_ON,
            title=payload.hands_on_title,
            content=payload.hands_on_content,
            order_index=2,
        )
    )
    db.add(module)
    db.flush()

    if payload.quiz is not None:
        module.quiz = _build_quiz_from_schema(module, payload.quiz)

    db.commit()
    return HRModuleDetailResponse.model_validate(_get_module_or_404(db, module.id))


def update_module(db: Session, module_id: int, payload: LearningModuleUpdate) -> HRModuleDetailResponse:
    module = _get_module_or_404(db, module_id)

    for field in ("title", "description", "learning_objectives", "passing_score", "is_published", "is_public_to_all"):
        value = getattr(payload, field)
        if value is not None:
            setattr(module, field, value)

    stage_map = {stage.stage_type: stage for stage in module.stages}
    if payload.theory_title is not None or payload.theory_content is not None:
        theory = stage_map.get(StageType.THEORY)
        if theory is None:
            theory = LearningStage(
                module_id=module.id,
                stage_type=StageType.THEORY,
                title=payload.theory_title or "Theory",
                content=payload.theory_content or "",
                order_index=1,
            )
            db.add(theory)
        else:
            if payload.theory_title is not None:
                theory.title = payload.theory_title
            if payload.theory_content is not None:
                theory.content = payload.theory_content

    if payload.hands_on_title is not None or payload.hands_on_content is not None:
        hands_on = stage_map.get(StageType.HANDS_ON)
        if hands_on is None:
            hands_on = LearningStage(
                module_id=module.id,
                stage_type=StageType.HANDS_ON,
                title=payload.hands_on_title or "Hands-On Activity",
                content=payload.hands_on_content or "",
                order_index=2,
            )
            db.add(hands_on)
        else:
            if payload.hands_on_title is not None:
                hands_on.title = payload.hands_on_title
            if payload.hands_on_content is not None:
                hands_on.content = payload.hands_on_content

    if payload.quiz is not None:
        if module.quiz is not None:
            db.delete(module.quiz)
            db.flush()
        module.quiz = _build_quiz_from_schema(module, payload.quiz)

    db.commit()
    return HRModuleDetailResponse.model_validate(_get_module_or_404(db, module.id))


def assign_module(db: Session, module_id: int, employee_ids: list[int], assigned_by: int) -> dict[str, object]:
    _get_module_or_404(db, module_id)
    unique_ids = list(dict.fromkeys(employee_ids))

    employees = db.execute(
        select(User).where(User.id.in_(unique_ids), User.role == UserRole.EMPLOYEE)
    ).scalars().all()
    found_ids = {emp.id for emp in employees}
    missing = [eid for eid in unique_ids if eid not in found_ids]
    if missing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid employee IDs: {missing}",
        )

    newly_assigned = 0
    for emp_id in unique_ids:
        existing_assign = db.execute(
            select(ModuleAssignment).where(
                ModuleAssignment.module_id == module_id,
                ModuleAssignment.employee_id == emp_id,
            )
        ).scalar_one_or_none()
        if existing_assign is None:
            db.add(
                ModuleAssignment(
                    module_id=module_id,
                    employee_id=emp_id,
                    assigned_by=assigned_by,
                )
            )
            newly_assigned += 1

        existing_progress = db.execute(
            select(LearningProgress).where(
                LearningProgress.module_id == module_id,
                LearningProgress.employee_id == emp_id,
            )
        ).scalar_one_or_none()
        if existing_progress is None:
            db.add(LearningProgress(module_id=module_id, employee_id=emp_id))

    db.commit()
    return {
        "module_id": module_id,
        "assigned_employee_ids": unique_ids,
        "newly_assigned_count": newly_assigned,
    }


def list_hr_modules(db: Session) -> list[HRModuleSummaryResponse]:
    modules = db.execute(
        select(LearningModule).order_by(LearningModule.created_at.desc())
    ).scalars().all()

    results: list[HRModuleSummaryResponse] = []
    for mod in modules:
        assigned_count = db.execute(
            select(func.count(ModuleAssignment.id)).where(ModuleAssignment.module_id == mod.id)
        ).scalar_one()
        completed_count = db.execute(
            select(func.count(LearningProgress.id)).where(
                LearningProgress.module_id == mod.id,
                LearningProgress.is_completed.is_(True),
            )
        ).scalar_one()
        results.append(
            HRModuleSummaryResponse(
                id=mod.id,
                title=mod.title,
                description=mod.description,
                learning_objectives=mod.learning_objectives,
                passing_score=mod.passing_score,
                is_published=mod.is_published,
                is_public_to_all=mod.is_public_to_all,
                assigned_count=assigned_count,
                completed_count=completed_count,
                created_at=mod.created_at,
                updated_at=mod.updated_at,
            )
        )
    return results


def get_hr_module_detail(db: Session, module_id: int) -> HRModuleDetailResponse:
    return HRModuleDetailResponse.model_validate(_get_module_or_404(db, module_id))


def list_employees_for_hr(db: Session) -> list[HREmployeeOptionResponse]:
    users = db.execute(
        select(User).where(User.role == UserRole.EMPLOYEE).order_by(User.full_name.asc())
    ).scalars().all()
    return [HREmployeeOptionResponse.model_validate(u) for u in users]


def get_hr_reports(db: Session) -> list[HRReportItemResponse]:
    assignments = db.execute(
        select(ModuleAssignment, LearningModule, User)
        .join(LearningModule, ModuleAssignment.module_id == LearningModule.id)
        .join(User, ModuleAssignment.employee_id == User.id)
        .order_by(ModuleAssignment.assigned_at.desc())
    ).all()

    report: list[HRReportItemResponse] = []
    for assignment, module, employee in assignments:
        progress = db.execute(
            select(LearningProgress).where(
                LearningProgress.module_id == module.id,
                LearningProgress.employee_id == employee.id,
            )
        ).scalar_one_or_none()

        attempts_count = 0
        if module.quiz is not None:
            attempts_count = db.execute(
                select(func.count(QuizAttempt.id)).where(
                    QuizAttempt.quiz_id == module.quiz.id,
                    QuizAttempt.employee_id == employee.id,
                )
            ).scalar_one()

        report.append(
            HRReportItemResponse(
                module_id=module.id,
                module_title=module.title,
                passing_score=module.passing_score,
                employee_id=employee.id,
                employee_name=employee.full_name,
                employee_email=employee.email,
                assigned_at=assignment.assigned_at,
                theory_completed=progress.theory_completed if progress else False,
                hands_on_completed=progress.hands_on_completed if progress else False,
                quiz_passed=progress.quiz_passed if progress else False,
                best_score=progress.best_score if progress else None,
                attempts_count=attempts_count,
                is_completed=progress.is_completed if progress else False,
                completed_at=progress.completed_at if progress else None,
            )
        )
    return report


def _get_employee_or_404(db: Session, employee_id: int) -> User:
    employee = db.execute(
        select(User).where(User.id == employee_id, User.role == UserRole.EMPLOYEE)
    ).scalar_one_or_none()
    if employee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee not found.",
        )
    return employee


def _to_hr_attempt_summary(attempt: QuizAttempt) -> HRAttemptSummaryResponse:
    return HRAttemptSummaryResponse(
        attempt_id=attempt.id,
        quiz_id=attempt.quiz_id,
        score=attempt.score,
        correct_count=attempt.correct_count,
        total_questions=attempt.total_questions,
        passed=attempt.passed,
        submitted_at=attempt.submitted_at,
    )


def get_hr_employee_results(db: Session, employee_id: int) -> HREmployeePerformanceResponse:
    employee = _get_employee_or_404(db, employee_id)
    rows = db.execute(
        select(ModuleAssignment, LearningModule)
        .join(LearningModule, ModuleAssignment.module_id == LearningModule.id)
        .options(selectinload(LearningModule.quiz))
        .where(ModuleAssignment.employee_id == employee.id)
        .order_by(ModuleAssignment.assigned_at.desc())
    ).all()

    modules: list[HREmployeeModulePerformanceResponse] = []
    for assignment, module in rows:
        progress = db.execute(
            select(LearningProgress).where(
                LearningProgress.module_id == module.id,
                LearningProgress.employee_id == employee.id,
            )
        ).scalar_one_or_none()

        attempts: list[QuizAttempt] = []
        if module.quiz is not None:
            attempts = db.execute(
                select(QuizAttempt)
                .where(
                    QuizAttempt.quiz_id == module.quiz.id,
                    QuizAttempt.employee_id == employee.id,
                )
                .order_by(QuizAttempt.submitted_at.desc(), QuizAttempt.id.desc())
            ).scalars().all()

        modules.append(
            HREmployeeModulePerformanceResponse(
                module_id=module.id,
                module_title=module.title,
                passing_score=module.passing_score,
                assigned_at=assignment.assigned_at,
                theory_completed=progress.theory_completed if progress else False,
                hands_on_completed=progress.hands_on_completed if progress else False,
                quiz_passed=progress.quiz_passed if progress else False,
                best_score=progress.best_score if progress else None,
                attempts_count=len(attempts),
                is_completed=progress.is_completed if progress else False,
                completed_at=progress.completed_at if progress else None,
                attempts=[_to_hr_attempt_summary(a) for a in attempts],
            )
        )

    return HREmployeePerformanceResponse(
        employee=HREmployeeOptionResponse.model_validate(employee),
        modules=modules,
    )


def get_hr_employee_module_attempts(
    db: Session, employee_id: int, module_id: int
) -> HRModuleAttemptsResponse:
    employee = _get_employee_or_404(db, employee_id)
    module = _get_module_or_404(db, module_id)

    if not _is_assigned_to_user(db, module.id, employee.id) and not module.is_public_to_all:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee is not assigned to this module.",
        )

    if module.quiz is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No quiz configured for this module.",
        )

    attempts = db.execute(
        select(QuizAttempt)
        .where(
            QuizAttempt.quiz_id == module.quiz.id,
            QuizAttempt.employee_id == employee.id,
        )
        .order_by(QuizAttempt.submitted_at.desc(), QuizAttempt.id.desc())
    ).scalars().all()

    return HRModuleAttemptsResponse(
        employee=HREmployeeOptionResponse.model_validate(employee),
        module_id=module.id,
        module_title=module.title,
        passing_score=module.passing_score,
        quiz_title=module.quiz.title,
        attempts=[_to_hr_attempt_summary(a) for a in attempts],
    )


def get_hr_attempt_detail(
    db: Session, employee_id: int, attempt_id: int
) -> HRAttemptDetailResponse:
    employee = _get_employee_or_404(db, employee_id)
    attempt = db.execute(
        select(QuizAttempt)
        .options(
            selectinload(QuizAttempt.answers),
            selectinload(QuizAttempt.quiz)
            .selectinload(Quiz.module),
            selectinload(QuizAttempt.quiz)
            .selectinload(Quiz.questions)
            .selectinload(QuizQuestion.options),
        )
        .where(
            QuizAttempt.id == attempt_id,
            QuizAttempt.employee_id == employee.id,
        )
    ).scalar_one_or_none()

    if attempt is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quiz attempt not found for this employee.",
        )

    quiz = attempt.quiz
    module = quiz.module
    question_map = {q.id: q for q in quiz.questions}
    answer_by_q = {ans.question_id: ans for ans in attempt.answers}

    details: list[HRQuestionAnswerDetailResponse] = []
    for q_id, question in question_map.items():
        ans = answer_by_q.get(q_id)
        if ans is None:
            continue
        option_map = {opt.id: opt for opt in question.options}
        selected_opt = option_map.get(ans.selected_option_id)
        correct_opt = next((opt for opt in question.options if opt.is_correct), None)
        details.append(
            HRQuestionAnswerDetailResponse(
                question_id=q_id,
                question_text=question.question_text,
                selected_option_id=ans.selected_option_id,
                selected_option_text=selected_opt.option_text if selected_opt else "",
                correct_option_id=correct_opt.id if correct_opt else None,
                correct_option_text=correct_opt.option_text if correct_opt else None,
                is_correct=ans.is_correct,
                explanation=question.explanation,
            )
        )

    return HRAttemptDetailResponse(
        attempt_id=attempt.id,
        quiz_id=quiz.id,
        quiz_title=quiz.title,
        module_id=module.id,
        module_title=module.title,
        passing_score=module.passing_score,
        employee=HREmployeeOptionResponse.model_validate(employee),
        score=attempt.score,
        correct_count=attempt.correct_count,
        total_questions=attempt.total_questions,
        passed=attempt.passed,
        submitted_at=attempt.submitted_at,
        answers=details,
    )


def _build_employee_module_summary(
    db: Session, module: LearningModule, employee_id: int
) -> EmployeeModuleSummaryResponse:
    progress = db.execute(
        select(LearningProgress).where(
            LearningProgress.module_id == module.id,
            LearningProgress.employee_id == employee_id,
        )
    ).scalar_one_or_none()

    summary = (
        ProgressSummaryResponse.model_validate(progress)
        if progress is not None
        else ProgressSummaryResponse()
    )
    return EmployeeModuleSummaryResponse(
        id=module.id,
        title=module.title,
        description=module.description,
        learning_objectives=module.learning_objectives,
        passing_score=module.passing_score,
        is_published=module.is_published,
        is_public_to_all=module.is_public_to_all,
        has_quiz=module.quiz is not None,
        progress=summary,
    )


def list_accessible_modules(db: Session, user: User, assigned_only: bool = False) -> list[EmployeeModuleSummaryResponse]:
    assigned_ids = set(
        db.execute(
            select(ModuleAssignment.module_id).where(ModuleAssignment.employee_id == user.id)
        ).scalars().all()
    )

    modules = db.execute(
        select(LearningModule)
        .options(selectinload(LearningModule.quiz))
        .where(LearningModule.is_published.is_(True))
        .order_by(LearningModule.created_at.desc())
    ).scalars().all()

    accessible: list[EmployeeModuleSummaryResponse] = []
    for mod in modules:
        is_assigned = mod.id in assigned_ids
        if assigned_only:
            if is_assigned or mod.is_public_to_all:
                accessible.append(_build_employee_module_summary(db, mod, user.id))
        else:
            if is_assigned or mod.is_public_to_all or user.role in (UserRole.HR, UserRole.ADMIN):
                accessible.append(_build_employee_module_summary(db, mod, user.id))
    return accessible


def get_employee_module_detail(db: Session, module_id: int, user: User) -> EmployeeModuleSummaryResponse:
    module = _ensure_module_access(db, module_id, user)
    return _build_employee_module_summary(db, module, user.id)


def get_employee_progress_overview(db: Session, user: User) -> EmployeeProgressOverviewResponse:
    modules = list_accessible_modules(db, user, assigned_only=True)
    completed = sum(1 for m in modules if m.progress.is_completed)
    return EmployeeProgressOverviewResponse(
        total_modules=len(modules),
        completed_modules=completed,
        pending_modules=len(modules) - completed,
        modules=modules,
    )


def get_stage_content(db: Session, module_id: int, stage_type: StageType, user: User) -> LearningStageResponse:
    module = _ensure_module_access(db, module_id, user)
    if stage_type == StageType.HANDS_ON and user.role == UserRole.EMPLOYEE:
        progress = _get_or_create_progress(db, module_id, user.id)
        if not progress.theory_completed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Complete the Theory stage before accessing Hands-on.",
            )

    for stage in module.stages:
        if stage.stage_type == stage_type:
            return LearningStageResponse.model_validate(stage)

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"{stage_type.value} stage not found for this module.",
    )


def complete_stage(db: Session, module_id: int, stage_type: StageType, user: User) -> ProgressSummaryResponse:
    _ensure_module_access(db, module_id, user)
    progress = _get_or_create_progress(db, module_id, user.id)
    now = _utcnow()

    if stage_type == StageType.THEORY:
        if not progress.theory_completed:
            progress.theory_completed = True
            progress.theory_completed_at = now
    elif stage_type == StageType.HANDS_ON:
        if not progress.theory_completed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Complete the Theory stage before completing Hands-on.",
            )
        if not progress.hands_on_completed:
            progress.hands_on_completed = True
            progress.hands_on_completed_at = now

    db.commit()
    db.refresh(progress)
    return ProgressSummaryResponse.model_validate(progress)


def get_employee_quiz(db: Session, module_id: int, user: User) -> EmployeeQuizResponse:
    module = _ensure_module_access(db, module_id, user)
    if user.role == UserRole.EMPLOYEE:
        progress = _get_or_create_progress(db, module_id, user.id)
        if not progress.theory_completed or not progress.hands_on_completed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Complete Theory and Hands-on stages before attempting the Quiz.",
            )

    if module.quiz is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No quiz configured for this module.",
        )

    return EmployeeQuizResponse(
        id=module.quiz.id,
        module_id=module.id,
        title=module.quiz.title,
        allow_retakes=module.quiz.allow_retakes,
        passing_score=module.passing_score,
        questions=[
            EmployeeQuizQuestionResponse(
                id=q.id,
                question_text=q.question_text,
                order_index=q.order_index,
                options=[
                    EmployeeQuizOptionResponse(id=opt.id, option_text=opt.option_text)
                    for opt in q.options
                ],
            )
            for q in module.quiz.questions
        ],
    )


def submit_quiz(
    db: Session, module_id: int, payload: QuizSubmissionRequest, user: User
) -> QuizAttemptResultResponse:
    module = _ensure_module_access(db, module_id, user)
    progress = _get_or_create_progress(db, module_id, user.id)

    if user.role == UserRole.EMPLOYEE and (not progress.theory_completed or not progress.hands_on_completed):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Complete Theory and Hands-on stages before submitting the Quiz.",
        )

    quiz = module.quiz
    if quiz is None or not quiz.questions:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No quiz configured for this module.",
        )

    if not quiz.allow_retakes:
        prior_attempt = db.execute(
            select(QuizAttempt.id).where(
                QuizAttempt.quiz_id == quiz.id,
                QuizAttempt.employee_id == user.id,
            )
        ).scalar_one_or_none()
        if prior_attempt is not None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Quiz retakes are not permitted for this module.",
            )

    question_map = {q.id: q for q in quiz.questions}
    answer_map: dict[int, int] = {}
    for ans in payload.answers:
        if ans.question_id in answer_map:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Duplicate answers submitted for the same question.",
            )
        answer_map[ans.question_id] = ans.selected_option_id

    if set(answer_map.keys()) != set(question_map.keys()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="All quiz questions must be answered.",
        )

    correct_count = 0
    attempt = QuizAttempt(
        quiz_id=quiz.id,
        employee_id=user.id,
        score=0,
        correct_count=0,
        total_questions=len(question_map),
        passed=False,
    )
    feedback: list[QuizAnswerFeedback] = []

    for q_id, question in question_map.items():
        selected_option_id = answer_map[q_id]
        option_map = {opt.id: opt for opt in question.options}
        selected_option = option_map.get(selected_option_id)
        if selected_option is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid option {selected_option_id} for question {q_id}.",
            )
        is_correct = bool(selected_option.is_correct)
        if is_correct:
            correct_count += 1

        attempt.answers.append(
            QuizAnswer(
                question_id=q_id,
                selected_option_id=selected_option_id,
                is_correct=is_correct,
            )
        )
        feedback.append(
            QuizAnswerFeedback(
                question_id=q_id,
                question_text=question.question_text,
                selected_option_id=selected_option_id,
                is_correct=is_correct,
                explanation=question.explanation,
            )
        )

    score = round((correct_count / len(question_map)) * 100)
    passed = score >= module.passing_score
    attempt.correct_count = correct_count
    attempt.score = score
    attempt.passed = passed
    db.add(attempt)

    if progress.best_score is None or score > progress.best_score:
        progress.best_score = score
    if passed:
        progress.quiz_passed = True
        if not progress.is_completed:
            progress.is_completed = True
            progress.completed_at = _utcnow()

    db.commit()
    db.refresh(attempt)
    db.refresh(progress)

    return QuizAttemptResultResponse(
        id=attempt.id,
        quiz_id=quiz.id,
        module_id=module.id,
        score=attempt.score,
        correct_count=attempt.correct_count,
        total_questions=attempt.total_questions,
        passed=attempt.passed,
        passing_score=module.passing_score,
        module_completed=progress.is_completed,
        allow_retakes=quiz.allow_retakes,
        submitted_at=attempt.submitted_at,
        feedback=feedback,
    )


def get_quiz_results(db: Session, module_id: int, user: User) -> list[QuizAttemptResultResponse]:
    module = _ensure_module_access(db, module_id, user)
    if module.quiz is None:
        return []

    progress = _get_or_create_progress(db, module_id, user.id)
    attempts = db.execute(
        select(QuizAttempt)
        .options(selectinload(QuizAttempt.answers))
        .where(
            QuizAttempt.quiz_id == module.quiz.id,
            QuizAttempt.employee_id == user.id,
        )
        .order_by(QuizAttempt.submitted_at.desc(), QuizAttempt.id.desc())
    ).scalars().all()

    question_map = {q.id: q for q in module.quiz.questions}
    results: list[QuizAttemptResultResponse] = []
    for attempt in attempts:
        feedback = [
            QuizAnswerFeedback(
                question_id=ans.question_id,
                question_text=question_map[ans.question_id].question_text
                if ans.question_id in question_map
                else "",
                selected_option_id=ans.selected_option_id,
                is_correct=ans.is_correct,
                explanation=question_map[ans.question_id].explanation
                if ans.question_id in question_map
                else None,
            )
            for ans in attempt.answers
        ]
        results.append(
            QuizAttemptResultResponse(
                id=attempt.id,
                quiz_id=module.quiz.id,
                module_id=module.id,
                score=attempt.score,
                correct_count=attempt.correct_count,
                total_questions=attempt.total_questions,
                passed=attempt.passed,
                passing_score=module.passing_score,
                module_completed=progress.is_completed,
                allow_retakes=module.quiz.allow_retakes,
                submitted_at=attempt.submitted_at,
                feedback=feedback,
            )
        )
    return results
