import hashlib
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.rag.chunker import clean_text
from app.ai.rag.models import KnowledgeDocument
from app.ai.rag.pipeline import RAGPipeline
from app.ai.security.guardrails import redact_sensitive_text
from app.models.user import UserRole

ALLOWED_TEXT_EXTENSIONS = {".txt", ".md", ".markdown", ".csv", ".json"}
MAX_UPLOAD_BYTES = 2 * 1024 * 1024  # 2 MB
MAX_CONTENT_CHARS = 200_000
VALID_ROLE_VALUES = {r.value for r in UserRole}
DOCUMENT_CATEGORIES = [
    "Company Overview",
    "Services and Business Information",
    "Organizational Structure",
    "Employee Responsibilities",
    "Onboarding Guidelines",
    "Company Policies",
    "HR Policy",
    "Training and Learning Guidelines",
    "General",
]


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def compute_content_hash(content: str) -> str:
    normalized = clean_text(content)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def normalize_allowed_roles(roles: list[str] | None) -> list[str]:
    if roles is None or len(roles) == 0:
        return [UserRole.EMPLOYEE.value, UserRole.HR.value, UserRole.ADMIN.value]
    cleaned: list[str] = []
    for role in roles:
        r = str(role).strip()
        if r not in VALID_ROLE_VALUES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid role '{r}'. Allowed roles: Employee, HR, Admin.",
            )
        if r not in cleaned:
            cleaned.append(r)
    return cleaned


def extract_text_from_upload(filename: str | None, raw_bytes: bytes) -> tuple[str, str]:
    """Extract clean text from an uploaded file and return (safe_filename, extracted_text)."""
    safe_name = Path(filename or "document.txt").name.strip() or "document.txt"
    if len(raw_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file exceeds the 2 MB size limit.",
        )
    if not raw_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    ext = Path(safe_name).suffix.lower()
    if ext == ".pdf":
        try:
            from pypdf import PdfReader  # type: ignore[import-not-found]
        except ImportError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="PDF extraction is not available on this server; please upload Markdown (.md) or plain text (.txt).",
            ) from exc

        try:
            reader = PdfReader(BytesIO(raw_bytes))
            page_blocks: list[str] = []
            for page_idx, page in enumerate(reader.pages, start=1):
                page_text = clean_text(page.extract_text() or "")
                if page_text:
                    page_blocks.append(f"[Page {page_idx}]\n{page_text}")
            extracted = "\n\n".join(page_blocks)
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to extract text from PDF: {redact_sensitive_text(str(exc))}",
            ) from exc
    elif ext in ALLOWED_TEXT_EXTENSIONS or ext == "":
        if b"\x00" in raw_bytes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Binary files are not supported. Upload .md, .txt, .csv, or .json files.",
            )
        try:
            extracted = raw_bytes.decode("utf-8")
        except UnicodeDecodeError:
            extracted = raw_bytes.decode("latin-1")
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file extension '{ext}'. Supported formats: .md, .txt, .csv, .json, .pdf.",
        )

    cleaned = clean_text(extracted)
    if len(cleaned) < 10:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Extracted document text is too short (minimum 10 characters).",
        )
    if len(cleaned) > MAX_CONTENT_CHARS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Document content exceeds maximum length of {MAX_CONTENT_CHARS} characters.",
        )
    return safe_name, cleaned


def index_knowledge_document(
    db: Session,
    doc: KnowledgeDocument,
    pipeline: RAGPipeline,
) -> KnowledgeDocument:
    """Index (or remove if unapproved) a KnowledgeDocument in ChromaDB and persist status."""
    if not doc.is_approved:
        try:
            pipeline.vector_store.delete_document("org_document", doc.source_id)
        except Exception as exc:
            doc.indexing_status = "failed"
            doc.indexing_error = redact_sensitive_text(str(exc))[:500]
            db.commit()
            db.refresh(doc)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to remove unapproved document from index: {doc.indexing_error}",
            ) from exc
        doc.indexing_status = "not_indexed"
        doc.indexed_chunks = 0
        doc.indexing_error = None
        db.commit()
        db.refresh(doc)
        return doc

    allowed = doc.allowed_roles or [UserRole.EMPLOYEE.value, UserRole.HR.value, UserRole.ADMIN.value]
    try:
        chunk_count = pipeline.index_document(
            source_type="org_document",
            source_id=doc.source_id,
            title=doc.title,
            content=doc.content,
            extra_metadata={
                "category": doc.category,
                "is_approved": True,
                "allowed_roles": ",".join(allowed),
                "is_public_to_all": UserRole.EMPLOYEE.value in allowed,
            },
        )
    except Exception as exc:
        doc.indexing_status = "failed"
        doc.indexed_chunks = 0
        doc.indexing_error = redact_sensitive_text(str(exc))[:500]
        db.commit()
        db.refresh(doc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Document saved but vector indexing failed: {doc.indexing_error}",
        ) from exc

    doc.indexing_status = "indexed"
    doc.indexed_chunks = chunk_count
    doc.indexing_error = None
    doc.last_indexed_at = _utcnow()
    db.commit()
    db.refresh(doc)
    return doc


def create_knowledge_document(
    db: Session,
    pipeline: RAGPipeline,
    *,
    source_id: str,
    title: str,
    content: str,
    created_by: int,
    category: str = "HR Policy",
    filename: str | None = None,
    is_approved: bool = True,
    allowed_roles: list[str] | None = None,
    overwrite: bool = False,
) -> KnowledgeDocument:
    norm_source_id = source_id.strip()
    if not norm_source_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="source_id is required.")

    cleaned_content = clean_text(content)
    if len(cleaned_content) < 10:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Document content must be at least 10 characters.",
        )

    roles = normalize_allowed_roles(allowed_roles)
    content_hash = compute_content_hash(cleaned_content)

    existing_by_id = db.execute(
        select(KnowledgeDocument).where(KnowledgeDocument.source_id == norm_source_id)
    ).scalar_one_or_none()

    if existing_by_id is not None and not overwrite:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Document '{norm_source_id}' already exists. Use update/re-index or set overwrite=true.",
        )

    dup_content = db.execute(
        select(KnowledgeDocument).where(
            KnowledgeDocument.content_hash == content_hash,
            KnowledgeDocument.source_id != norm_source_id,
        )
    ).scalar_one_or_none()
    if dup_content is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Duplicate document content already indexed under source_id '{dup_content.source_id}'.",
        )

    if existing_by_id is not None:
        existing_by_id.title = title.strip()
        existing_by_id.category = category.strip() or "HR Policy"
        existing_by_id.content = cleaned_content
        existing_by_id.content_hash = content_hash
        if filename is not None:
            existing_by_id.filename = Path(filename).name
        existing_by_id.is_approved = is_approved
        existing_by_id.allowed_roles = roles
        existing_by_id.indexing_status = "pending"
        db.commit()
        db.refresh(existing_by_id)
        return index_knowledge_document(db, existing_by_id, pipeline)

    doc = KnowledgeDocument(
        source_id=norm_source_id,
        title=title.strip(),
        category=category.strip() or "HR Policy",
        content=cleaned_content,
        content_hash=content_hash,
        filename=Path(filename).name if filename else None,
        is_approved=is_approved,
        allowed_roles=roles,
        indexing_status="pending",
        created_by=created_by,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return index_knowledge_document(db, doc, pipeline)


def update_knowledge_document(
    db: Session,
    pipeline: RAGPipeline,
    source_id: str,
    *,
    title: str | None = None,
    category: str | None = None,
    content: str | None = None,
    is_approved: bool | None = None,
    allowed_roles: list[str] | None = None,
) -> KnowledgeDocument:
    doc = db.execute(
        select(KnowledgeDocument).where(KnowledgeDocument.source_id == source_id)
    ).scalar_one_or_none()
    if doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Knowledge document '{source_id}' not found.",
        )

    if title is not None:
        doc.title = title.strip()
    if category is not None:
        doc.category = category.strip() or doc.category
    if content is not None:
        cleaned = clean_text(content)
        if len(cleaned) < 10:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Document content must be at least 10 characters.",
            )
        new_hash = compute_content_hash(cleaned)
        dup = db.execute(
            select(KnowledgeDocument).where(
                KnowledgeDocument.content_hash == new_hash,
                KnowledgeDocument.source_id != source_id,
            )
        ).scalar_one_or_none()
        if dup is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Duplicate document content already exists under source_id '{dup.source_id}'.",
            )
        doc.content = cleaned
        doc.content_hash = new_hash
    if is_approved is not None:
        doc.is_approved = is_approved
    if allowed_roles is not None:
        doc.allowed_roles = normalize_allowed_roles(allowed_roles)

    doc.indexing_status = "pending"
    db.commit()
    db.refresh(doc)
    return index_knowledge_document(db, doc, pipeline)


def reindex_knowledge_document(
    db: Session,
    pipeline: RAGPipeline,
    source_id: str,
) -> KnowledgeDocument:
    doc = db.execute(
        select(KnowledgeDocument).where(KnowledgeDocument.source_id == source_id)
    ).scalar_one_or_none()
    if doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Knowledge document '{source_id}' not found.",
        )
    return index_knowledge_document(db, doc, pipeline)


def delete_knowledge_document(
    db: Session,
    pipeline: RAGPipeline,
    source_id: str,
) -> None:
    doc = db.execute(
        select(KnowledgeDocument).where(KnowledgeDocument.source_id == source_id)
    ).scalar_one_or_none()
    if doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Knowledge document '{source_id}' not found.",
        )
    pipeline.vector_store.delete_document("org_document", source_id)
    db.delete(doc)
    db.commit()


def list_knowledge_documents(db: Session) -> list[KnowledgeDocument]:
    return (
        db.execute(
            select(KnowledgeDocument).order_by(
                KnowledgeDocument.updated_at.desc(),
                KnowledgeDocument.id.desc(),
            )
        )
        .scalars()
        .all()
    )


def get_knowledge_document(db: Session, source_id: str) -> KnowledgeDocument:
    doc = db.execute(
        select(KnowledgeDocument).where(KnowledgeDocument.source_id == source_id)
    ).scalar_one_or_none()
    if doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Knowledge document '{source_id}' not found.",
        )
    return doc
