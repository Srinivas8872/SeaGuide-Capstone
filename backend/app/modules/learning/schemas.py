from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.modules.learning.models import StageType


class QuizOptionCreate(BaseModel):
    option_text: str = Field(..., min_length=1, max_length=500)
    is_correct: bool = False


class QuizQuestionCreate(BaseModel):
    question_text: str = Field(..., min_length=3, max_length=2000)
    explanation: str | None = Field(default=None, max_length=2000)
    order_index: int = Field(default=1, ge=1)
    options: list[QuizOptionCreate] = Field(..., min_length=2)

    @model_validator(mode="after")
    def validate_correct_option(self) -> "QuizQuestionCreate":
        if not any(opt.is_correct for opt in self.options):
            raise ValueError("Each quiz question must have at least one correct option.")
        return self


class QuizCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    allow_retakes: bool = True
    questions: list[QuizQuestionCreate] = Field(..., min_length=1)


class LearningModuleCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    description: str = Field(..., min_length=5, max_length=5000)
    learning_objectives: list[str] = Field(default_factory=list)
    passing_score: int = Field(default=70, ge=1, le=100)
    is_published: bool = False
    is_public_to_all: bool = False
    theory_title: str = Field(default="Theory", min_length=2, max_length=200)
    theory_content: str = Field(..., min_length=5)
    hands_on_title: str = Field(default="Hands-On Activity", min_length=2, max_length=200)
    hands_on_content: str = Field(..., min_length=5)
    quiz: QuizCreate | None = None

    @field_validator("learning_objectives")
    @classmethod
    def clean_objectives(cls, value: list[str]) -> list[str]:
        return [item.strip() for item in value if item and item.strip()]


class LearningModuleUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = Field(default=None, min_length=5, max_length=5000)
    learning_objectives: list[str] | None = None
    passing_score: int | None = Field(default=None, ge=1, le=100)
    is_published: bool | None = None
    is_public_to_all: bool | None = None
    theory_title: str | None = Field(default=None, min_length=2, max_length=200)
    theory_content: str | None = Field(default=None, min_length=5)
    hands_on_title: str | None = Field(default=None, min_length=2, max_length=200)
    hands_on_content: str | None = Field(default=None, min_length=5)
    quiz: QuizCreate | None = None

    @field_validator("learning_objectives")
    @classmethod
    def clean_objectives(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        return [item.strip() for item in value if item and item.strip()]


class ModuleAssignRequest(BaseModel):
    employee_ids: list[int] = Field(..., min_length=1)


class LearningStageResponse(BaseModel):
    id: int
    stage_type: StageType
    title: str
    content: str
    order_index: int

    model_config = ConfigDict(from_attributes=True)


class EmployeeQuizOptionResponse(BaseModel):
    """Quiz option returned to employees (never exposes is_correct)."""

    id: int
    option_text: str

    model_config = ConfigDict(from_attributes=True)


class EmployeeQuizQuestionResponse(BaseModel):
    id: int
    question_text: str
    order_index: int
    options: list[EmployeeQuizOptionResponse]

    model_config = ConfigDict(from_attributes=True)


class EmployeeQuizResponse(BaseModel):
    id: int
    module_id: int
    title: str
    allow_retakes: bool
    passing_score: int
    questions: list[EmployeeQuizQuestionResponse]


class HRQuizOptionResponse(BaseModel):
    id: int
    option_text: str
    is_correct: bool

    model_config = ConfigDict(from_attributes=True)


class HRQuizQuestionResponse(BaseModel):
    id: int
    question_text: str
    explanation: str | None
    order_index: int
    options: list[HRQuizOptionResponse]

    model_config = ConfigDict(from_attributes=True)


class HRQuizResponse(BaseModel):
    id: int
    module_id: int
    title: str
    allow_retakes: bool
    questions: list[HRQuizQuestionResponse]

    model_config = ConfigDict(from_attributes=True)


class QuizAnswerSubmit(BaseModel):
    question_id: int
    selected_option_id: int


class QuizSubmissionRequest(BaseModel):
    answers: list[QuizAnswerSubmit] = Field(..., min_length=1)


class QuizAnswerFeedback(BaseModel):
    question_id: int
    question_text: str
    selected_option_id: int
    is_correct: bool
    explanation: str | None = None


class QuizAttemptResultResponse(BaseModel):
    id: int
    quiz_id: int
    module_id: int
    score: int
    correct_count: int
    total_questions: int
    passed: bool
    passing_score: int
    module_completed: bool
    allow_retakes: bool
    submitted_at: datetime
    feedback: list[QuizAnswerFeedback] = Field(default_factory=list)


class ProgressSummaryResponse(BaseModel):
    theory_completed: bool = False
    hands_on_completed: bool = False
    quiz_passed: bool = False
    best_score: int | None = None
    is_completed: bool = False
    completed_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class EmployeeModuleSummaryResponse(BaseModel):
    id: int
    title: str
    description: str
    learning_objectives: list[str]
    passing_score: int
    is_published: bool
    is_public_to_all: bool
    has_quiz: bool
    progress: ProgressSummaryResponse


class EmployeeProgressOverviewResponse(BaseModel):
    total_modules: int
    completed_modules: int
    pending_modules: int
    modules: list[EmployeeModuleSummaryResponse]


class HRModuleSummaryResponse(BaseModel):
    id: int
    title: str
    description: str
    learning_objectives: list[str]
    passing_score: int
    is_published: bool
    is_public_to_all: bool
    assigned_count: int
    completed_count: int
    created_at: datetime
    updated_at: datetime


class HRModuleDetailResponse(BaseModel):
    id: int
    title: str
    description: str
    learning_objectives: list[str]
    passing_score: int
    is_published: bool
    is_public_to_all: bool
    stages: list[LearningStageResponse]
    quiz: HRQuizResponse | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class HREmployeeOptionResponse(BaseModel):
    id: int
    full_name: str
    email: str
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class HRReportItemResponse(BaseModel):
    module_id: int
    module_title: str
    passing_score: int
    employee_id: int
    employee_name: str
    employee_email: str
    assigned_at: datetime
    theory_completed: bool
    hands_on_completed: bool
    quiz_passed: bool
    best_score: int | None
    attempts_count: int
    is_completed: bool
    completed_at: datetime | None


class HRAttemptSummaryResponse(BaseModel):
    attempt_id: int
    quiz_id: int
    score: int
    correct_count: int
    total_questions: int
    passed: bool
    submitted_at: datetime


class HREmployeeModulePerformanceResponse(BaseModel):
    module_id: int
    module_title: str
    passing_score: int
    assigned_at: datetime
    theory_completed: bool
    hands_on_completed: bool
    quiz_passed: bool
    best_score: int | None
    attempts_count: int
    is_completed: bool
    completed_at: datetime | None
    attempts: list[HRAttemptSummaryResponse] = Field(default_factory=list)


class HREmployeePerformanceResponse(BaseModel):
    employee: HREmployeeOptionResponse
    modules: list[HREmployeeModulePerformanceResponse] = Field(default_factory=list)


class HRModuleAttemptsResponse(BaseModel):
    employee: HREmployeeOptionResponse
    module_id: int
    module_title: str
    passing_score: int
    quiz_title: str
    attempts: list[HRAttemptSummaryResponse] = Field(default_factory=list)


class HRQuestionAnswerDetailResponse(BaseModel):
    question_id: int
    question_text: str
    selected_option_id: int
    selected_option_text: str
    correct_option_id: int | None
    correct_option_text: str | None
    is_correct: bool
    explanation: str | None = None


class HRAttemptDetailResponse(BaseModel):
    attempt_id: int
    quiz_id: int
    quiz_title: str
    module_id: int
    module_title: str
    passing_score: int
    employee: HREmployeeOptionResponse
    score: int
    correct_count: int
    total_questions: int
    passed: bool
    submitted_at: datetime
    answers: list[HRQuestionAnswerDetailResponse] = Field(default_factory=list)
