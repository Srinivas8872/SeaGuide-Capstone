# Backend Test Report

- **Command Executed:** `backend\.venv\Scripts\python.exe -m pytest tests/backend -v`
- **Execution Date:** 2026-12-17
- **Duration:** `266.77s` (4m 26s)
- **Result:** **PASS**

## Summary Counts

- **Total Tests:** 57
- **Passed:** 57
- **Failed:** 0
- **Skipped:** 0
- **Warnings:** 1 (`chromadb/telemetry/opentelemetry/__init__.py:128` Python 3.14 `DeprecationWarning`)

## Test File Breakdown

| Test File | Tests | Passed | Failed | Scope Covered |
|---|---:|---:|---:|---|
| `test_adaptive_quiz_generation.py` | 3 | 3 | 0 | Adaptive difficulties, Groq validation/fallback, error redaction |
| `test_agent.py` | 4 | 4 | 0 | Agent health, role-filtered tools, confirmation, prompt injection, JSON view |
| `test_ai_rag.py` | 11 | 11 | 0 | Embeddings, ChromaDB persistence, upload/duplicates, RBAC, citations, Nexora 10-question suite |
| `test_attendance.py` | 4 | 4 | 0 | Work sessions, breaks, duration math, isolation |
| `test_auth.py` | 10 | 10 | 0 | Registration, password hashing, JWT, cookies, CSRF, RBAC |
| `test_bootstrap.py` | 1 | 1 | 0 | Initial Admin bootstrap & login |
| `test_database.py` | 7 | 7 | 0 | SQLite connection, idempotent `init_db`, employee constraints, lifespan |
| `test_learning.py` | 5 | 5 | 0 | Module CRUD, assignment isolation, sequential stages, quiz retakes |
| `test_mcp.py` | 1 | 1 | 0 | FastMCP tool discovery & execution |
| `test_response_formatter.py` | 4 | 4 | 0 | Markdown formatting for learning, attendance, timesheets, knowledge |
| `test_role_auth_and_hr_provisioning.py` | 2 | 2 | 0 | HR provisioning idempotency & Admin-only separation |
| `test_security_and_integration.py` | 1 | 1 | 0 | Cross-module Employee/HR/Admin security matrix |
| `test_timesheets.py` | 4 | 4 | 0 | Daily timesheet CRUD, attendance cap, AI draft, HR review |
