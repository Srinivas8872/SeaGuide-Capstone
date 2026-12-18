from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.ai.quiz.models import AIQuizDraftStatus
from app.modules.learning.schemas import QuizCreate


class AssistantAskRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=1000)


class AssistantSourceResponse(BaseModel):
    source_type: str
    source_id: str
    title: str
    category: str | None = None
    module_id: int | None = None
    module_name: str | None = None
    section: str | None = None
    page_number: int | None = None
    chunk_index: int | None = None
    reference: str | None = None
    similarity: float
    excerpt: str


class AssistantAskResponse(BaseModel):
    answer: str
    sources: list[AssistantSourceResponse] = Field(default_factory=list)
    sufficient_context: bool
    used_fallback: bool
    blocked_reason: str | None = None


class RAGDocumentCreateRequest(BaseModel):
    source_id: str = Field(..., min_length=1, max_length=100)
    title: str = Field(..., min_length=2, max_length=200)
    content: str = Field(..., min_length=10, max_length=200000)
    category: str = Field(default="HR Policy", min_length=2, max_length=100)
    is_approved: bool = True
    allowed_roles: list[str] | None = None
    overwrite: bool = False


class RAGDocumentUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=200)
    category: str | None = Field(default=None, min_length=2, max_length=100)
    content: str | None = Field(default=None, min_length=10, max_length=200000)
    is_approved: bool | None = None
    allowed_roles: list[str] | None = None


class KnowledgeDocumentResponse(BaseModel):
    id: int
    source_id: str
    title: str
    category: str
    filename: str | None = None
    is_approved: bool
    allowed_roles: list[str]
    indexing_status: str
    indexing_error: str | None = None
    indexed_chunks: int
    last_indexed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class KnowledgeDocumentDetailResponse(KnowledgeDocumentResponse):
    content: str


class AIQuizGenerateRequest(BaseModel):
    module_id: int | None = None
    title: str | None = Field(default=None, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    learning_objectives: list[str] | None = None
    theory_content: str | None = Field(default=None, max_length=12000)
    hands_on_content: str | None = Field(default=None, max_length=12000)
    question_count: int = Field(default=5, ge=1, le=15)
    difficulty: Literal["easy", "medium", "hard", "mixed"] = "medium"


class AIQuizDraftApproveRequest(BaseModel):
    edited_quiz: QuizCreate | None = None
    review_notes: str | None = Field(default=None, max_length=1000)


class AIQuizDraftRejectRequest(BaseModel):
    review_notes: str | None = Field(default=None, max_length=1000)


class AIQuizDraftResponse(BaseModel):
    id: int
    module_id: int
    created_by: int
    title: str
    difficulty: str
    question_count: int
    questions_json: list[dict]
    status: AIQuizDraftStatus
    review_notes: str | None
    reviewed_by: int | None
    reviewed_at: datetime | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
