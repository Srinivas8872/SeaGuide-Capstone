# SeaGuide – Full Stack Test Report

- **Test Date:** 2026-12-17
- **Environment:** Windows, Python `3.14.6`, Pytest `9.2.0`, Vitest `5.1.2`, Vite `8.4.4`, Playwright `1.66.0` (headless Chrome)

| Suite | Exact Command | Total | Passed | Failed | Duration | Status |
|---|---|---:|---:|---:|---:|---|
| Backend Pytest | `backend\.venv\Scripts\python.exe -m pytest tests/backend -v` | 58 | 58 | 0 | 192.80s | **COMPLETE** |
| Frontend Vitest | `npm run test -- --run` | 11 | 11 | 0 | 74.95s | **COMPLETE** |
| Frontend ESLint | `npm run lint` | 1 | 1 | 0 | — | **COMPLETE** |
| Frontend Vite Build | `npm run build` | 1 | 1 | 0 | 3.98s | **COMPLETE** |
| Playwright E2E | `backend\.venv\Scripts\python.exe -m pytest tests/e2e/test_e2e_workflows.py -v` | 1 | 1 | 0 | 74.03s | **COMPLETE** |

- **Warnings:** 1 pre-existing upstream `chromadb` Python 3.14 `DeprecationWarning` (`asyncio.iscoroutinefunction`).
- **Known Limitations:** Live Groq API calls blocked in sandboxed terminal; Docker & CI deferred to Phase 6.
- **Evidence:** [QA-EXECUTION-SUMMARY.md](../qa-final/QA-EXECUTION-SUMMARY.md)
