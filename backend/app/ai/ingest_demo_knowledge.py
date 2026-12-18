import json
import re
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.rag.chunker import clean_text
from app.ai.rag.documents import (
    compute_content_hash,
    create_knowledge_document,
    update_knowledge_document,
)
from app.ai.rag.models import KnowledgeDocument
from app.ai.rag.pipeline import RAGPipeline
from app.core.config import PROJECT_ROOT
from app.db.init_db import init_db
from app.db.session import SessionLocal
from app.models.user import User, UserRole

DEFAULT_DEMO_DIR = PROJECT_ROOT / "docs" / "demo-company-knowledge"

_FALLBACK_METADATA: dict[str, tuple[str, str]] = {
    "company-overview.md": ("demo-company-overview", "Company Overview"),
    "company-services.md": ("demo-company-services", "Services and Business Information"),
    "organizational-structure.md": ("demo-organizational-structure", "Organizational Structure"),
    "employee-responsibilities.md": ("demo-employee-responsibilities", "Employee Responsibilities"),
    "employee-onboarding.md": ("demo-employee-onboarding", "Onboarding Guidelines"),
    "workplace-guidelines.md": ("demo-workplace-guidelines", "Company Policies"),
}

_TITLE_RE = re.compile(r"^#\s+(.+?)\s*$", re.MULTILINE)
_DOC_ID_RE = re.compile(r"\*\*Document ID:\*\*\s*`?([a-zA-Z0-9_-]+)`?")
_CATEGORY_RE = re.compile(r"\*\*Category:\*\*\s*(.+?)\s*$", re.MULTILINE)


def parse_demo_markdown(file_path: Path) -> dict[str, str]:
    """Extract document metadata and cleaned content from a demo Markdown file."""
    raw = file_path.read_text(encoding="utf-8")
    cleaned = clean_text(raw)

    title_match = _TITLE_RE.search(cleaned)
    id_match = _DOC_ID_RE.search(cleaned)
    cat_match = _CATEGORY_RE.search(cleaned)

    fallback_id, fallback_cat = _FALLBACK_METADATA.get(
        file_path.name,
        (file_path.stem.lower().replace("_", "-"), "General"),
    )

    source_id = id_match.group(1).strip() if id_match else fallback_id
    category = cat_match.group(1).strip() if cat_match else fallback_cat
    title = title_match.group(1).strip() if title_match else file_path.stem.replace("-", " ").title()

    return {
        "source_id": source_id,
        "title": title,
        "category": category,
        "filename": file_path.name,
        "content": cleaned,
    }


def _resolve_ingestor_user_id(db: Session, created_by: int | None = None) -> int:
    if created_by is not None:
        return created_by
    for role in (UserRole.HR, UserRole.ADMIN, UserRole.EMPLOYEE):
        user = db.execute(select(User).where(User.role == role)).scalars().first()
        if user is not None:
            return user.id
    raise RuntimeError("No user found in database. Create an HR or Admin user before ingesting demo knowledge.")


def ingest_demo_knowledge(
    db: Session,
    pipeline: RAGPipeline | None = None,
    *,
    demo_dir: Path | None = None,
    created_by: int | None = None,
    approve: bool = True,
    allowed_roles: list[str] | None = None,
) -> dict[str, object]:
    """Idempotently ingest all demo company Markdown documents into SQLite and ChromaDB."""
    target_dir = demo_dir or DEFAULT_DEMO_DIR
    if not target_dir.exists() or not target_dir.is_dir():
        raise FileNotFoundError(f"Demo knowledge directory not found: {target_dir}")

    files = sorted(target_dir.glob("*.md"))
    active_pipeline = pipeline or RAGPipeline()
    owner_id = _resolve_ingestor_user_id(db, created_by=created_by)
    roles = allowed_roles or [UserRole.EMPLOYEE.value, UserRole.HR.value, UserRole.ADMIN.value]

    summary: dict[str, object] = {
        "documents_discovered": len(files),
        "documents_created": 0,
        "documents_updated": 0,
        "documents_up_to_date": 0,
        "documents_indexed": 0,
        "total_chunks_indexed": 0,
        "failed_documents": [],
    }

    for file_path in files:
        try:
            meta = parse_demo_markdown(file_path)
            source_id = meta["source_id"]
            content_hash = compute_content_hash(meta["content"])

            existing = db.execute(
                select(KnowledgeDocument).where(KnowledgeDocument.source_id == source_id)
            ).scalar_one_or_none()

            if existing is None:
                doc = create_knowledge_document(
                    db,
                    active_pipeline,
                    source_id=source_id,
                    title=meta["title"],
                    content=meta["content"],
                    created_by=owner_id,
                    category=meta["category"],
                    filename=meta["filename"],
                    is_approved=approve,
                    allowed_roles=roles,
                    overwrite=False,
                )
                summary["documents_created"] = int(summary["documents_created"]) + 1
                if doc.indexing_status == "indexed":
                    summary["documents_indexed"] = int(summary["documents_indexed"]) + 1
                    summary["total_chunks_indexed"] = int(summary["total_chunks_indexed"]) + doc.indexed_chunks
            else:
                needs_update = (
                    existing.content_hash != content_hash
                    or existing.title != meta["title"]
                    or existing.category != meta["category"]
                    or existing.is_approved != approve
                    or sorted(existing.allowed_roles or []) != sorted(roles)
                    or (approve and existing.indexing_status != "indexed")
                )
                if not needs_update:
                    summary["documents_up_to_date"] = int(summary["documents_up_to_date"]) + 1
                    if existing.indexing_status == "indexed":
                        summary["documents_indexed"] = int(summary["documents_indexed"]) + 1
                        summary["total_chunks_indexed"] = int(summary["total_chunks_indexed"]) + existing.indexed_chunks
                    continue

                doc = update_knowledge_document(
                    db,
                    active_pipeline,
                    source_id,
                    title=meta["title"],
                    category=meta["category"],
                    content=meta["content"],
                    is_approved=approve,
                    allowed_roles=roles,
                )
                summary["documents_updated"] = int(summary["documents_updated"]) + 1
                if doc.indexing_status == "indexed":
                    summary["documents_indexed"] = int(summary["documents_indexed"]) + 1
                    summary["total_chunks_indexed"] = int(summary["total_chunks_indexed"]) + doc.indexed_chunks
        except Exception as exc:
            db.rollback()
            failed = summary["failed_documents"]
            assert isinstance(failed, list)
            failed.append({"file": file_path.name, "reason": str(exc)})

    summary["collection_chunk_count"] = active_pipeline.vector_store.count()
    return summary


def main() -> None:
    init_db()
    with SessionLocal() as db:
        result = ingest_demo_knowledge(db)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
