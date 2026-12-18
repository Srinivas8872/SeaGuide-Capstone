from functools import lru_cache
import logging

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.evaluation.benchmark import run_ai_evaluation
from app.ai.llm.groq_client import GroqService
from app.ai.metrics_service import get_admin_ai_metrics
from app.ai.quiz.generator import AIQuizGenerator
from app.ai.quiz.models import AIQuizDraft
from app.ai.rag.documents import (
    DOCUMENT_CATEGORIES,
    create_knowledge_document,
    delete_knowledge_document,
    extract_text_from_upload,
    get_knowledge_document,
    list_knowledge_documents,
    reindex_knowledge_document,
    update_knowledge_document,
)
from app.ai.rag.pipeline import RAGPipeline
from app.ai.security.guardrails import redact_sensitive_text
from app.ai.schemas import (
    AIQuizDraftApproveRequest,
    AIQuizDraftRejectRequest,
    AIQuizDraftResponse,
    AIQuizGenerateRequest,
    AssistantAskRequest,
    AssistantAskResponse,
    AssistantSourceResponse,
    KnowledgeDocumentDetailResponse,
    KnowledgeDocumentResponse,
    RAGDocumentCreateRequest,
    RAGDocumentUpdateRequest,
)
from app.core.config import get_settings
from app.db.session import get_db
from app.models.user import User, UserRole
from app.modules.auth.dependencies import (
    get_current_user,
    require_roles,
    verify_csrf_for_cookie_auth,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/ai", tags=["AI & RAG"])


@lru_cache
def get_rag_pipeline() -> RAGPipeline:
    return RAGPipeline()


def get_quiz_generator() -> AIQuizGenerator:
    return AIQuizGenerator()


@router.get("/health")
def ai_health() -> dict:
    settings = get_settings()
    pipeline = get_rag_pipeline()
    return {
        "status": "ok",
        "groq_configured": GroqService().is_configured(),
        "groq_model": settings.groq_model,
        "embedding_model": settings.embedding_model,
        "indexed_chunks_count": pipeline.vector_store.count(),
    }


@router.post("/rag/sync")
def sync_rag_knowledge_base(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
    __: None = Depends(verify_csrf_for_cookie_auth),
) -> dict[str, int]:
    pipeline = get_rag_pipeline()
    mod_stats = pipeline.sync_learning_modules(db)
    doc_stats = pipeline.sync_knowledge_documents(db)
    return {
        **mod_stats,
        **doc_stats,
        "collection_chunk_count": pipeline.vector_store.count(),
    }


@router.get("/rag/categories", response_model=list[str])
def list_document_categories(
    _: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
) -> list[str]:
    return DOCUMENT_CATEGORIES


@router.get("/rag/documents", response_model=list[KnowledgeDocumentResponse])
def list_org_documents(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
) -> list[KnowledgeDocumentResponse]:
    docs = list_knowledge_documents(db)
    return [KnowledgeDocumentResponse.model_validate(d) for d in docs]


@router.get("/rag/documents/{source_id}", response_model=KnowledgeDocumentDetailResponse)
def get_org_document_detail(
    source_id: str,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
) -> KnowledgeDocumentDetailResponse:
    doc = get_knowledge_document(db, source_id)
    return KnowledgeDocumentDetailResponse.model_validate(doc)


@router.post("/rag/documents", status_code=status.HTTP_201_CREATED)
def index_org_document(
    payload: RAGDocumentCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
    __: None = Depends(verify_csrf_for_cookie_auth),
) -> dict[str, object]:
    doc = create_knowledge_document(
        db,
        get_rag_pipeline(),
        source_id=payload.source_id,
        title=payload.title,
        content=payload.content,
        created_by=current_user.id,
        category=payload.category,
        is_approved=payload.is_approved,
        allowed_roles=payload.allowed_roles,
        overwrite=payload.overwrite,
    )
    return {
        "id": doc.id,
        "source_id": doc.source_id,
        "title": doc.title,
        "category": doc.category,
        "is_approved": doc.is_approved,
        "allowed_roles": doc.allowed_roles,
        "indexing_status": doc.indexing_status,
        "indexed_chunks": doc.indexed_chunks,
    }


@router.post(
    "/rag/documents/upload",
    response_model=KnowledgeDocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_org_document(
    file: UploadFile = File(...),
    source_id: str = Form(..., min_length=1, max_length=100),
    title: str = Form(..., min_length=2, max_length=200),
    category: str = Form(default="HR Policy", min_length=2, max_length=100),
    is_approved: bool = Form(default=True),
    allowed_roles: str = Form(default="Employee,HR,Admin"),
    overwrite: bool = Form(default=False),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
    __: None = Depends(verify_csrf_for_cookie_auth),
) -> KnowledgeDocumentResponse:
    raw_bytes = await file.read()
    safe_name, extracted_text = extract_text_from_upload(file.filename, raw_bytes)
    roles = [r.strip() for r in allowed_roles.split(",") if r.strip()]
    doc = create_knowledge_document(
        db,
        get_rag_pipeline(),
        source_id=source_id,
        title=title,
        content=extracted_text,
        created_by=current_user.id,
        category=category,
        filename=safe_name,
        is_approved=is_approved,
        allowed_roles=roles,
        overwrite=overwrite,
    )
    return KnowledgeDocumentResponse.model_validate(doc)


@router.put("/rag/documents/{source_id}", response_model=KnowledgeDocumentResponse)
def update_org_document(
    source_id: str,
    payload: RAGDocumentUpdateRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
    __: None = Depends(verify_csrf_for_cookie_auth),
) -> KnowledgeDocumentResponse:
    doc = update_knowledge_document(
        db,
        get_rag_pipeline(),
        source_id=source_id,
        title=payload.title,
        category=payload.category,
        content=payload.content,
        is_approved=payload.is_approved,
        allowed_roles=payload.allowed_roles,
    )
    return KnowledgeDocumentResponse.model_validate(doc)


@router.post("/rag/documents/{source_id}/reindex", response_model=KnowledgeDocumentResponse)
def reindex_org_document(
    source_id: str,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
    __: None = Depends(verify_csrf_for_cookie_auth),
) -> KnowledgeDocumentResponse:
    doc = reindex_knowledge_document(db, get_rag_pipeline(), source_id=source_id)
    return KnowledgeDocumentResponse.model_validate(doc)


@router.delete("/rag/documents/{source_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_org_document(
    source_id: str,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
    __: None = Depends(verify_csrf_for_cookie_auth),
) -> Response:
    delete_knowledge_document(db, get_rag_pipeline(), source_id=source_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/assistant/ask", response_model=AssistantAskResponse)
def ask_assistant(
    payload: AssistantAskRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    _: None = Depends(verify_csrf_for_cookie_auth),
) -> AssistantAskResponse:
    try:
        result = get_rag_pipeline().ask(db, current_user, payload.question)
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("AI Assistance request failed: %s", redact_sensitive_text(str(exc)))
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI Assistance is temporarily unavailable. Please try again shortly.",
        ) from exc
    return AssistantAskResponse(
        answer=result.answer,
        sources=[
            AssistantSourceResponse(
                source_type=s.source_type,
                source_id=s.source_id,
                title=s.title,
                category=s.category,
                module_id=s.module_id,
                module_name=s.module_name,
                section=s.section,
                page_number=s.page_number,
                chunk_index=s.chunk_index,
                reference=s.reference,
                similarity=s.similarity,
                excerpt=s.excerpt,
            )
            for s in result.sources
        ],
        sufficient_context=result.sufficient_context,
        used_fallback=result.used_fallback,
        blocked_reason=result.blocked_reason,
    )


@router.post(
    "/quiz/generate",
    response_model=AIQuizDraftResponse,
    status_code=status.HTTP_201_CREATED,
)
def generate_quiz_draft(
    payload: AIQuizGenerateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
    _: None = Depends(verify_csrf_for_cookie_auth),
) -> AIQuizDraftResponse:
    draft = get_quiz_generator().generate_draft(
        db=db,
        creator_id=current_user.id,
        module_id=payload.module_id,
        title=payload.title,
        description=payload.description,
        learning_objectives=payload.learning_objectives,
        theory_content=payload.theory_content,
        hands_on_content=payload.hands_on_content,
        question_count=payload.question_count,
        difficulty=payload.difficulty,
    )
    return AIQuizDraftResponse.model_validate(draft)


@router.get("/quiz/drafts", response_model=list[AIQuizDraftResponse])
def list_quiz_drafts(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
) -> list[AIQuizDraftResponse]:
    drafts = db.execute(
        select(AIQuizDraft).order_by(AIQuizDraft.created_at.desc(), AIQuizDraft.id.desc())
    ).scalars().all()
    return [AIQuizDraftResponse.model_validate(d) for d in drafts]


@router.post("/quiz/drafts/{draft_id}/approve", response_model=AIQuizDraftResponse)
def approve_quiz_draft(
    draft_id: int,
    payload: AIQuizDraftApproveRequest = AIQuizDraftApproveRequest(),
    db: Session = Depends(get_db),
    reviewer: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
    _: None = Depends(verify_csrf_for_cookie_auth),
) -> AIQuizDraftResponse:
    draft = get_quiz_generator().approve_draft(
        db=db,
        draft_id=draft_id,
        reviewer_id=reviewer.id,
        edited_quiz=payload.edited_quiz,
        review_notes=payload.review_notes,
    )
    return AIQuizDraftResponse.model_validate(draft)


@router.post("/quiz/drafts/{draft_id}/reject", response_model=AIQuizDraftResponse)
def reject_quiz_draft(
    draft_id: int,
    payload: AIQuizDraftRejectRequest = AIQuizDraftRejectRequest(),
    db: Session = Depends(get_db),
    reviewer: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
    _: None = Depends(verify_csrf_for_cookie_auth),
) -> AIQuizDraftResponse:
    draft = get_quiz_generator().reject_draft(
        db=db,
        draft_id=draft_id,
        reviewer_id=reviewer.id,
        review_notes=payload.review_notes,
    )
    return AIQuizDraftResponse.model_validate(draft)


@router.get("/evaluation/run")
def run_evaluation_benchmark(
    _: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
) -> dict:
    return run_ai_evaluation()


@router.get("/metrics")
def get_ai_ml_metrics(
    start_date: str | None = None,
    end_date: str | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict:
    pipeline = get_rag_pipeline()
    return get_admin_ai_metrics(
        db,
        indexed_chunks_count=pipeline.vector_store.count(),
        start_date=start_date,
        end_date=end_date,
    )
