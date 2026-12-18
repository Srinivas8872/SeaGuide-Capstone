# SeaGuide – AI Agent & RAG Architecture

- **RAG Pipeline (`backend/app/ai/rag/`):**
  - `chunker.py` (`500` chars, `100` overlap, Markdown heading & `[Page N]` preservation)
  - `embeddings/embedding_service.py` (`all-MiniLM-L6-v2`, normalized vectors)
  - `vector_store.py` (`ChromaKnowledgeStore`, cosine similarity, deterministic chunk IDs)
  - `documents.py` & `models.py` (`KnowledgeDocument`, SHA-256 duplicate prevention, role-based `allowed_roles`)
  - `pipeline.py` (multi-topic query expansion, cross-document diversity, `rag_relevance_threshold=0.35`, role authorization, grounded Groq synthesis with safe excerpt fallback)
- **AI Agent (`backend/app/agents/` & `backend/app/mcp/`):**
  - 5-node LangGraph `StateGraph`: `guard_input` → `select_tool` → `check_permissions` → `execute_mcp_tool` → `synthesize_response`.
  - FastMCP (`SeaGuide-MCP`) with 12 role-filtered tools (`8` Employee/HR/Admin, `4` HR/Admin-only).
  - Persistent SQLite history (`AgentConversation`, `AgentMessage`) + `ConversationMemoryStore` hydration.
- **Telemetry (`backend/app/ai/telemetry.py`):** Captures provider/model, actual/estimated tokens, component latencies (ms), and fallback counts.
