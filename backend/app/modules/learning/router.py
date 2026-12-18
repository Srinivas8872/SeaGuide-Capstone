from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User, UserRole
from app.modules.auth.dependencies import (
    get_current_user,
    require_roles,
    verify_csrf_for_cookie_auth,
)
from app.modules.learning import service
from app.modules.learning.models import StageType
from app.modules.learning.schemas import (
    EmployeeModuleSummaryResponse,
    EmployeeProgressOverviewResponse,
    EmployeeQuizResponse,
    HRAttemptDetailResponse,
    HREmployeeOptionResponse,
    HREmployeePerformanceResponse,
    HRModuleAttemptsResponse,
    HRModuleDetailResponse,
    HRModuleSummaryResponse,
    HRReportItemResponse,
    LearningModuleCreate,
    LearningModuleUpdate,
    LearningStageResponse,
    ModuleAssignRequest,
    ProgressSummaryResponse,
    QuizAttemptResultResponse,
    QuizSubmissionRequest,
)

router = APIRouter(prefix="/api/learning", tags=["Learning Management"])


# --- HR / Admin Endpoints ---


@router.post(
    "/modules",
    response_model=HRModuleDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_learning_module(
    payload: LearningModuleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
    _: None = Depends(verify_csrf_for_cookie_auth),
) -> HRModuleDetailResponse:
    return service.create_module(db, payload, current_user.id)


@router.get("/hr/modules", response_model=list[HRModuleSummaryResponse])
def list_hr_modules(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
) -> list[HRModuleSummaryResponse]:
    return service.list_hr_modules(db)


@router.get("/hr/modules/{module_id}", response_model=HRModuleDetailResponse)
def get_hr_module_detail(
    module_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
) -> HRModuleDetailResponse:
    return service.get_hr_module_detail(db, module_id)


@router.put("/modules/{module_id}", response_model=HRModuleDetailResponse)
def update_learning_module(
    module_id: int,
    payload: LearningModuleUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
    __: None = Depends(verify_csrf_for_cookie_auth),
) -> HRModuleDetailResponse:
    return service.update_module(db, module_id, payload)


@router.post("/modules/{module_id}/assign")
def assign_learning_module(
    module_id: int,
    payload: ModuleAssignRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
    _: None = Depends(verify_csrf_for_cookie_auth),
) -> dict[str, object]:
    return service.assign_module(db, module_id, payload.employee_ids, current_user.id)


@router.get("/hr/employees", response_model=list[HREmployeeOptionResponse])
def list_hr_employees(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
) -> list[HREmployeeOptionResponse]:
    return service.list_employees_for_hr(db)


@router.get("/hr/reports", response_model=list[HRReportItemResponse])
def get_hr_learning_reports(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
) -> list[HRReportItemResponse]:
    return service.get_hr_reports(db)


@router.get(
    "/hr/employees/{employee_id}/results",
    response_model=HREmployeePerformanceResponse,
)
def get_hr_employee_results(
    employee_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
) -> HREmployeePerformanceResponse:
    return service.get_hr_employee_results(db, employee_id)


@router.get(
    "/hr/employees/{employee_id}/modules/{module_id}/attempts",
    response_model=HRModuleAttemptsResponse,
)
def get_hr_employee_module_attempts(
    employee_id: int,
    module_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
) -> HRModuleAttemptsResponse:
    return service.get_hr_employee_module_attempts(db, employee_id, module_id)


@router.get(
    "/hr/employees/{employee_id}/attempts/{attempt_id}",
    response_model=HRAttemptDetailResponse,
)
def get_hr_attempt_detail(
    employee_id: int,
    attempt_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
) -> HRAttemptDetailResponse:
    return service.get_hr_attempt_detail(db, employee_id, attempt_id)


# --- Employee & Authenticated Learning Endpoints ---


@router.get("/modules/published", response_model=list[EmployeeModuleSummaryResponse])
def list_published_modules(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[EmployeeModuleSummaryResponse]:
    return service.list_accessible_modules(db, current_user, assigned_only=False)


@router.get("/modules/assigned", response_model=list[EmployeeModuleSummaryResponse])
def list_assigned_modules(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[EmployeeModuleSummaryResponse]:
    return service.list_accessible_modules(db, current_user, assigned_only=True)


@router.get("/progress", response_model=EmployeeProgressOverviewResponse)
def get_my_learning_progress(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> EmployeeProgressOverviewResponse:
    return service.get_employee_progress_overview(db, current_user)


@router.get("/modules/{module_id}", response_model=EmployeeModuleSummaryResponse)
def get_module_overview(
    module_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> EmployeeModuleSummaryResponse:
    return service.get_employee_module_detail(db, module_id, current_user)


@router.get("/modules/{module_id}/theory", response_model=LearningStageResponse)
def get_module_theory(
    module_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> LearningStageResponse:
    return service.get_stage_content(db, module_id, StageType.THEORY, current_user)


@router.get("/modules/{module_id}/hands-on", response_model=LearningStageResponse)
def get_module_hands_on(
    module_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> LearningStageResponse:
    return service.get_stage_content(db, module_id, StageType.HANDS_ON, current_user)


@router.post(
    "/modules/{module_id}/stages/{stage_type}/complete",
    response_model=ProgressSummaryResponse,
)
def complete_learning_stage(
    module_id: int,
    stage_type: StageType,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: None = Depends(verify_csrf_for_cookie_auth),
) -> ProgressSummaryResponse:
    return service.complete_stage(db, module_id, stage_type, current_user)


@router.get("/modules/{module_id}/quiz", response_model=EmployeeQuizResponse)
def get_module_quiz(
    module_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> EmployeeQuizResponse:
    return service.get_employee_quiz(db, module_id, current_user)


@router.post("/modules/{module_id}/quiz/submit", response_model=QuizAttemptResultResponse)
def submit_module_quiz(
    module_id: int,
    payload: QuizSubmissionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: None = Depends(verify_csrf_for_cookie_auth),
) -> QuizAttemptResultResponse:
    return service.submit_quiz(db, module_id, payload, current_user)


@router.get("/modules/{module_id}/quiz/results", response_model=list[QuizAttemptResultResponse])
def get_module_quiz_results(
    module_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[QuizAttemptResultResponse]:
    return service.get_quiz_results(db, module_id, current_user)
