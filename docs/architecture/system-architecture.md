# SeaGuide – System Architecture

SeaGuide is a full-stack employee onboarding, learning, attendance, timesheet, and AI-assisted work-management platform.

## High-Level Components

```
React + Vite + Tailwind CSS (frontend/src)
        │  REST / JSON (JWT Bearer + HttpOnly Cookie + CSRF)
        ▼
FastAPI Application (backend/app/main.py)
  ├── Auth & RBAC (modules/auth)
  ├── Learning Management (modules/learning)
  ├── Attendance & Breaks (modules/attendance)
  ├── Daily Timesheets & AI Drafts (modules/timesheets, ai/timesheet)
  ├── AI Assistance & RAG (ai/rag, ai/embeddings, ai/llm, storage/chroma)
  └── AI Agent & MCP (agents/graph.py, mcp/server.py, agents/models.py)
        │
        ├──► SQLite (storage/seaguide.db)
        ├──► ChromaDB (storage/chroma/seaguide_knowledge)
        └──► Groq API (openai/gpt-oss-20b)
```

For detailed module docs, see [backend-architecture.md](backend-architecture.md), [frontend-architecture.md](frontend-architecture.md), and [ai-agent-architecture.md](ai-agent-architecture.md).
