# SeaGuide – AI Architecture (Track 2)

See [ai-agent-architecture.md](../architecture/ai-agent-architecture.md), [ai-rag.md](../ai-rag.md), and [ai-agent-mcp.md](../ai-agent-mcp.md).

- **Embeddings:** `all-MiniLM-L6-v2` (`SentenceTransformer`, normalized vectors).
- **Vector Store:** ChromaDB `PersistentClient` (`storage/chroma`, collection `seaguide_knowledge`, cosine space).
- **LLM:** `GroqService` (`openai/gpt-oss-20b`, timeout `20.0s`) with deterministic excerpt/formatter fallbacks.
- **Agent:** LangGraph 5-node `StateGraph` + FastMCP (`SeaGuide-MCP`, 12 role-filtered tools) + SQLite `AgentConversation`/`AgentMessage` history.
- **Telemetry:** `backend/app/ai/telemetry.py` (`AITelemetryCollector`).
