# SeaGuide

**SeaGuide** is an AI-powered Employee Onboarding, Learning & Work Management Platform built with a FastAPI + SQLAlchemy + SQLite backend, React + Vite + Tailwind CSS frontend, and Groq + Sentence Transformers + ChromaDB + LangGraph + FastMCP AI services.

## Implemented Modules

- **Database & Core** ([docs/database.md](docs/database.md)): SQLite + SQLAlchemy 2.x ORM with startup initialization (`storage/seaguide.db`).
- **Authentication & RBAC** ([docs/authentication.md](docs/authentication.md)): `bcrypt` password hashing, JWT + `HttpOnly` cookies, CSRF protection, and `Employee` / `HR` / `Admin` roles.
- **Employee Learning Management** ([docs/learning.md](docs/learning.md)): Sequential `Theory -> Hands-on -> Quiz -> Completion` workflow, HR module/quiz management, and individual quiz-results tracking.
- **Attendance & Work Management** ([docs/attendance.md](docs/attendance.md)): Explicit work/break session tracking, UTC storage, `Asia/Kolkata` display, and daily/weekly summaries.
- **Daily AI-Assisted Timesheets** ([docs/timesheets.md](docs/timesheets.md)): Daily timesheets validated against completed attendance hours with HR/Admin review.
- **AI/ML & RAG Integration** ([docs/ai-rag.md](docs/ai-rag.md)): ChromaDB + `all-MiniLM-L6-v2` RAG Knowledge Assistant (`FloatingAIAssistant` and `/ai-assistant`) with compact expandable citations, HR/Admin document upload/approval, HR-reviewed AI Quiz Generation, and AI-assisted daily timesheet drafting.
- **AI Agent, MCP & Persistent History** ([docs/ai-agent-mcp.md](docs/ai-agent-mcp.md)): 5-node LangGraph workflow + FastMCP (`SeaGuide-MCP`, 12 role-filtered tools) with server-side RBAC, sensitive-action confirmation, optional JSON view, and SQLite-persisted conversation history (`agent_conversations` / `agent_messages`).
- **Admin AI/ML Metrics Dashboard**: Admin-only monitoring view at `/admin/ai-metrics` backed by `GET /api/ai/metrics` (enforcing `Admin` RBAC with HTTP 403 for HR/Employee), displaying live runtime telemetry (LLM requests, latency, token usage, MCP tool executions) and historical RAG/Agent/Security evaluation results with date filtering.

## Architecture & Deliverable Docs

- [System Architecture](docs/architecture/system-architecture.md)
- [Track 1 – Full Stack Repository](docs/track-1-full-stack/README.md)
- [Track 2 – AI/ML GenAI Repository](docs/track-2-ai-ml-genai/README.md)
- [Docker Deployment Guide](docs/track-1-full-stack/DOCKER-DEPLOYMENT-GUIDE.md)
- [QA Execution Summary](docs/qa-final/QA-EXECUTION-SUMMARY.md)

## Setup & Installation

### 1. Environment Variables
Copy `.env.example` to `.env` at the project root and set your own `SECRET_KEY` and `GROQ_API_KEY`:

```powershell
Copy-Item .env.example .env
```

### 2. Backend Setup
```powershell
python -m venv backend\.venv
.\backend\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
```

Start the backend API (initializes SQLite tables automatically on startup):
```powershell
$env:PYTHONPATH = "backend"
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### 3. Demo Knowledge Base (Nexora Technologies – Fictional Demo Data)
The `docs/demo-company-knowledge/` directory contains six Markdown documents for **Nexora Technologies**, a **fictional demonstration company** created exclusively for capstone testing (not real company data or legal policy). After creating an HR or Admin user, ingest them idempotently into SQLite & ChromaDB:
```powershell
$env:PYTHONPATH = "backend"
.\backend\.venv\Scripts\python.exe -m app.ai.ingest_demo_knowledge
```

### 4. Frontend Setup
```powershell
cd frontend
npm install
npm run dev
```

### 5. Docker Compose Setup & Startup
Ensure `.env` exists at the project root with your `SECRET_KEY` and `GROQ_API_KEY`, then build and start the `backend` (`http://localhost:8000`) and `frontend` (`http://localhost:5173`) services with persistent `seaguide_sqlite` and `seaguide_chroma` volumes:

```powershell
docker compose up -d --build
docker compose ps
```

Stop containers while preserving SQLite and ChromaDB volumes:
```powershell
docker compose down
```

See [Docker Deployment Guide](docs/track-1-full-stack/DOCKER-DEPLOYMENT-GUIDE.md) for full container, persistence, and backup details.

## Running Tests & Evaluations

```powershell
# Backend unit & integration tests (59 tests)
.\backend\.venv\Scripts\python.exe -m pytest tests\backend -v

# Frontend tests, ESLint, and production build (14 Vitest tests)
cd frontend
npm run test -- --run
npm run lint
npm run build

# Playwright E2E (requires Google Chrome)
cd ..
.\backend\.venv\Scripts\python.exe -m pytest tests\e2e\test_e2e_workflows.py -v

# Full AI/ML RAG + Agent evaluation & latency benchmark
$env:PYTHONPATH = "backend"
.\backend\.venv\Scripts\python.exe -m app.ai.evaluation.full_eval
```

## Known Limitations
- **Live Groq Verification Pending:** Live Groq LLM (`openai/gpt-oss-20b`) verification and live token/cost measurement remain pending due to outbound network restrictions in the sandboxed test environment; deterministic excerpt/formatter fallbacks are verified offline.
- **PDF Uploads:** `.pdf` ingestion requires `pypdf` (not included in `backend/requirements.txt`); `.md`, `.txt`, `.csv`, and `.json` work out of the box.
- **CI/CD & Docker:** Deferred to a subsequent phase (`docker/` and `.github/workflows/` are not yet configured).
