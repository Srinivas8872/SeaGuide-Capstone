# SeaGuide – Testing Strategy (Phase 8 QA)

## 1. Overview

SeaGuide uses a multi-layered testing pyramid to verify correctness, security, data isolation, and end-to-end user workflows across the modular monolith backend (FastAPI + SQLAlchemy + SQLite + ChromaDB + LangGraph/FastMCP) and the React/Vite/Tailwind frontend.

## 2. Test Layers

### A. Backend Unit & Module Tests (`tests/backend/`)
- **Isolation:** Each test module uses an isolated temporary SQLite database (`tmp_path` or `tempfile.TemporaryDirectory`) and temporary ChromaDB directory (`CHROMA_PERSIST_DIRECTORY`). Production/development `storage/seaguide.db` is never touched.
- **Deterministic AI Mocking:** Groq LLM calls are mocked or run with placeholder API key fallback so automated tests are deterministic, fast, and require no live Groq API key.
- **MCP Verification:** `tests/backend/test_mcp.py` performs an actual local MCP client-server stdio integration test using FastMCP tool discovery and execution.
- **Scope Covered:**
  - Database setup, constraints, and lifespan (`test_database.py`)
  - Authentication, bcrypt hashing, JWT validation, CSRF, and RBAC (`test_auth.py`, `test_bootstrap.py`, `test_role_auth_and_hr_provisioning.py`)
  - Learning Management & sequential Theory → Hands-on → Quiz workflow (`test_learning.py`)
  - Attendance & Work Management duration calculations and state transitions (`test_attendance.py`)
  - Daily Timesheets, attendance hour validation, and approval workflow (`test_timesheets.py`)
  - RAG embeddings, ChromaDB persistence, and AI quiz/timesheet generation (`test_ai_rag.py`, `test_adaptive_quiz_generation.py`)
  - LangGraph AI Agent, response formatting, JSON sanitization, and security (`test_agent.py`, `test_response_formatter.py`)

### B. Cross-Module API Integration & Security Matrix (`tests/backend/test_security_and_integration.py`)
- Exercises real FastAPI routes end-to-end over HTTP via `TestClient`:
  - Employee, HR, and Admin role separation (`401 Unauthorized` vs `403 Forbidden`)
  - Prevention of privilege escalation on `/api/auth/register`
  - CSRF enforcement on cookie-authenticated state-changing requests
  - Cross-employee data isolation across learning, attendance, timesheets, and agent tools
  - Verification that passwords, JWTs, and API keys never appear in API or agent JSON responses

### C. Frontend Component Tests (`frontend/src/__tests__/SeaGuideUI.test.jsx`)
- **Framework:** Vitest + React Testing Library + jsdom.
- **Scope Covered:**
  - `MarkdownMessage` rendering (headings, bold text, lists, tables)
  - `LoginPage` role selection cards, show/hide password toggle, and client-side role-mismatch handling
  - `ProtectedRoute` and `RoleRoute` redirect behavior
  - `AgentAssistantPage` Markdown default view, `View JSON`, `Copy JSON` (clipboard confirmation), and `Text View` switching

### D. End-to-End Browser Tests (`tests/e2e/test_e2e_workflows.py`)
- **Framework:** Playwright (`playwright.sync_api`) driving headless system Chrome (`channel="chrome"`).
- **Environment:** Spawns an isolated Uvicorn backend on `127.0.0.1:18000` (with a fresh temporary SQLite DB seeded with E2E Admin, HR, and Employee accounts and `GROQ_API_KEY="your-groq-api-key-here"`) and an isolated Vite dev server on `127.0.0.1:15173`.
- **Scope Covered:**
  - **Admin workflow:** Role-based login, Admin Dashboard access, employee table visibility.
  - **HR workflow:** Role-based login, create & publish learning module with manual quiz, assign module to employee, visit HR Attendance and HR Timesheet dashboards.
  - **Employee workflow (Mobile 375x812 viewport):** Role-based login, zero horizontal overflow check, `/admin` access denial redirect, sequential Theory → Hands-on → Quiz completion and pass result, Attendance Start Work → Start Break → End Break → End Work, AI Agent chat (`Show my learning progress`) → Markdown response → `View JSON` → `Text View`.

## 3. Running Tests

```powershell
# Backend unit, integration & security tests (50 tests)
& "F:\Seanergy.ai\AI Generalist Training\SeaGuide\backend\.venv\Scripts\python.exe" -m pytest tests/backend -v

# Frontend component tests, lint & production build
cd frontend
npm test
npm run lint
npm run build

# Playwright E2E browser workflow test (requires system Chrome)
& "F:\Seanergy.ai\AI Generalist Training\SeaGuide\backend\.venv\Scripts\python.exe" -m pytest tests/e2e/test_e2e_workflows.py -v
```
