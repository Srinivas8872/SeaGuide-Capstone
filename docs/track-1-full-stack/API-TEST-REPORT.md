# SeaGuide – API Test Report

- **Test Date:** 2026-12-17
- **Verification Method:** FastAPI `TestClient` across 13 backend test modules (`58 passed`) + Playwright E2E against live Uvicorn (`1 passed`).

| API Group | Endpoints Verified | Status | Evidence |
|---|---|---|---|
| Auth & RBAC | `/api/auth/register`, `/login`, `/me`, `/logout`, `/hr/provision` | **COMPLETE** | `test_auth.py`, `test_bootstrap.py`, `test_role_auth_and_hr_provisioning.py` |
| Learning | `/api/learning/modules`, `/assign`, `/theory`, `/hands-on`, `/quiz`, `/hr/*` | **COMPLETE** | `test_learning.py`, `test_e2e_workflows.py` |
| Attendance | `/api/attendance/start-work`, `/start-break`, `/end-break`, `/end-work`, `/summary`, `/hr/*` | **COMPLETE** | `test_attendance.py`, `test_e2e_workflows.py` |
| Timesheets | `/api/timesheets/today`, `/entries`, `/ai-draft`, `/submit`, `/hr/*` | **COMPLETE** | `test_timesheets.py` |
| AI & RAG | `/api/ai/health`, `/rag/sync`, `/rag/documents*`, `/rag/categories`, `/assistant/ask`, `/quiz/*`, `/evaluation/run` | **COMPLETE** | `test_ai_rag.py`, `test_adaptive_quiz_generation.py` |
| AI Agent & History | `/api/agent/health`, `/tools`, `/conversations*`, `/chat` | **COMPLETE** | `test_agent.py`, `test_mcp.py`, `test_e2e_workflows.py` |
