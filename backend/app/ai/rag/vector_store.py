from pathlib import Path
from typing import Any

import chromadb

from app.core.config import PROJECT_ROOT, get_settings


def _resolve_chroma_path(raw_path: str | None = None) -> Path:
    settings = get_settings()
    path = Path(raw_path or settings.chroma_persist_directory)
    if not path.is_absolute():
        path = (PROJECT_ROOT / path).resolve()
    path.mkdir(parents=True, exist_ok=True)
    return path


class ChromaKnowledgeStore:
    """Persistent ChromaDB vector store for SeaGuide knowledge chunks."""

    def __init__(
        self,
        persist_directory: str | None = None,
        collection_name: str = "seaguide_knowledge",
    ) -> None:
        self.persist_path = _resolve_chroma_path(persist_directory)
        self.collection_name = collection_name
        self._client = chromadb.PersistentClient(path=str(self.persist_path))
        self._collection = self._client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def count(self) -> int:
        return self._collection.count()

    def delete_document(self, source_type: str, source_id: str) -> None:
        self._collection.delete(
            where={
                "$and": [
                    {"source_type": source_type},
                    {"source_id": str(source_id)},
                ]
            }
        )

    def upsert_document(
        self,
        source_type: str,
        source_id: str,
        title: str,
        chunks: list[str],
        embeddings: list[list[float]],
        extra_metadata: dict[str, Any] | None = None,
        chunk_metadatas: list[dict[str, Any]] | None = None,
    ) -> int:
        # Remove old chunks first so updates never leave stale or duplicate chunks.
        self.delete_document(source_type, str(source_id))
        if not chunks:
            return 0

        ids: list[str] = []
        metadatas: list[dict[str, Any]] = []
        base_meta = dict(extra_metadata or {})
        for idx, _ in enumerate(chunks):
            ids.append(f"{source_type}:{source_id}:chunk:{idx}")
            meta: dict[str, Any] = {
                "source_type": source_type,
                "source_id": str(source_id),
                "title": title,
                "chunk_index": idx,
                "reference": f"Chunk {idx + 1}",
            }
            for k, v in base_meta.items():
                if isinstance(v, (str, int, float, bool)):
                    meta[k] = v
            if chunk_metadatas and idx < len(chunk_metadatas):
                for k, v in chunk_metadatas[idx].items():
                    if isinstance(v, (str, int, float, bool)):
                        meta[k] = v
            metadatas.append(meta)

        self._collection.upsert(
            ids=ids,
            documents=chunks,
            embeddings=embeddings,
            metadatas=metadatas,
        )
        return len(chunks)

    def query(
        self,
        query_embedding: list[float],
        top_k: int = 4,
        where_filter: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        if not query_embedding or self.count() == 0:
            return []

        n_results = min(top_k, self.count())
        kwargs: dict[str, Any] = {
            "query_embeddings": [query_embedding],
            "n_results": n_results,
            "include": ["documents", "metadatas", "distances"],
        }
        if where_filter:
            kwargs["where"] = where_filter

        raw = self._collection.query(**kwargs)
        docs = raw.get("documents", [[]])[0]
        metas = raw.get("metadatas", [[]])[0]
        dists = raw.get("distances", [[]])[0]

        results: list[dict[str, Any]] = []
        for doc, meta, dist in zip(docs, metas, dists):
            similarity = max(0.0, 1.0 - float(dist))
            safe_meta = meta or {}
            chunk_idx = safe_meta.get("chunk_index")
            results.append(
                {
                    "content": doc,
                    "title": safe_meta.get("title", "Unknown"),
                    "source_type": safe_meta.get("source_type", "document"),
                    "source_id": safe_meta.get("source_id", ""),
                    "category": safe_meta.get("category"),
                    "module_id": safe_meta.get("module_id"),
                    "module_name": safe_meta.get("module_name"),
                    "section": safe_meta.get("section"),
                    "page_number": safe_meta.get("page_number"),
                    "chunk_index": chunk_idx,
                    "reference": safe_meta.get("reference")
                    or (f"Chunk {int(chunk_idx) + 1}" if chunk_idx is not None else None),
                    "is_public_to_all": safe_meta.get("is_public_to_all", True),
                    "allowed_roles": safe_meta.get("allowed_roles"),
                    "is_approved": safe_meta.get("is_approved", True),
                    "similarity": round(similarity, 4),
                    "metadata": safe_meta,
                }
            )
        return results
