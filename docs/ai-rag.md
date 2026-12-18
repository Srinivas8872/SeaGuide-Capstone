# SeaGuide – AI/ML & RAG Integration (Phase 6)

## Overview

Phase 6 introduces grounded AI capabilities to SeaGuide using **Groq** (`llama-3.1-8b-instant` default), **Sentence Transformers** (`all-MiniLM-L6-v2`), and **ChromaDB** (`storage/chroma`), while preserving all Phase 3–5C validations and workflows.

## AI Architecture (`backend/app/ai/`)

- **`llm/groq_client.py`**: Centralized `GroqService` reading `GROQ_API_KEY`, `GROQ_MODEL`, and `GROQ_TIMEOUT_SECONDS` from environment variables with safe fallback errors (`AIServiceUnavailableError`, `LLMResponseError`).
- **`embeddings/embedding_service.py`**: Lazy-loaded `EmbeddingService` using `all-MiniLM-L6-v2` with normalized embeddings.
- **`rag/`**:
  - `chunker.py`: Cleans and splits text into overlapping chunks (`rag_chunk_size=500`, `rag_chunk_overlap=100`).
  - `vector_store.py`: `ChromaKnowledgeStore` backed by `chromadb.PersistentClient` (`storage/chroma`), using cosine similarity and deterministic chunk IDs (`upsert_document`, `delete_document`).
  - `pipeline.py`: `RAGPipeline` for syncing published `LearningModule`s, indexing organizational docs, role-based retrieval filtering, relevance thresholding (`rag_relevance_threshold=0.35`), and grounded answer generation.
- **`quiz/`**: `AIQuizDraft` model (`ai_quiz_drafts`) and `AIQuizGenerator` producing Pydantic-validated drafts (`Pending` -> HR/Admin `Approved` or `Rejected`). Never auto-publishes.
- **`timesheet/draft_generator.py`**: `StructuredActivityDraftGenerator` implementing `TimesheetDraftGenerator`, refining real Attendance & Learning records with Groq when configured while keeping `minutes_spent = 0` for uncertain durations and falling back safely when unconfigured.
- **`security/guardrails.py`**: Input sanitization, prompt-injection detection, `<retrieved_context>` untrusted-data wrapping, and sensitive key redaction.
- **`evaluation/benchmark.py`**: Reproducible 5-case benchmark (`run_ai_evaluation`) testing RAG relevance, multi-module retrieval, unanswerable threshold rejection, prompt-injection detection, and quiz JSON validation.

## API Endpoints (`/api/ai`)

- `GET /api/ai/health` — Reports Groq configuration status, model names, and ChromaDB chunk count (never exposes API keys).
- `POST /api/ai/assistant/ask` (`get_current_user`) — Employee AI Knowledge Assistant.
- `POST /api/ai/rag/sync` (`HR`/`Admin`) — Syncs published learning modules into ChromaDB.
- `POST /api/ai/rag/documents` (`HR`/`Admin`) — Indexes organizational policy/knowledge documents.
- `POST /api/ai/quiz/generate` (`HR`/`Admin`) — Generates a `Pending` `AIQuizDraft`.
- `GET /api/ai/quiz/drafts` (`HR`/`Admin`) — Lists AI quiz drafts.
- `POST /api/ai/quiz/drafts/{draft_id}/approve` (`HR`/`Admin`) — Approves and publishes draft questions to `Quiz`.
- `POST /api/ai/quiz/drafts/{draft_id}/reject` (`HR`/`Admin`) — Rejects a draft.
- `GET /api/ai/evaluation/run` (`HR`/`Admin`) — Executes the reproducible evaluation benchmark.

## Environment Variables

See `.env.example`:
- `GROQ_API_KEY` (never commit real keys)
- `GROQ_MODEL` (default `llama-3.1-8b-instant`)
- `EMBEDDING_MODEL` (default `all-MiniLM-L6-v2`)
- `CHROMA_PERSIST_DIRECTORY` (default `./storage/chroma`)
- `RAG_RELEVANCE_THRESHOLD` (default `0.35`)

## Limitations

- Groq LLM calls require a valid `GROQ_API_KEY` in `.env` at runtime; when unconfigured, the Knowledge Assistant falls back to returning grounded excerpts and Timesheet Drafts fall back to structured activity descriptions.
- Automated tests mock `GroqService` to avoid external API costs and network dependencies.
