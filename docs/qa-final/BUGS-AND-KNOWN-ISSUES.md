# Bugs and Known Issues

- **Execution Date:** 2026-12-17

## 1. High-Severity Issues

### BUG-001: Floating AI Assistance FAB overlaps AI Agent Send button on Mobile (`375×812`)
- **Severity:** High
- **Status:** **RESOLVED & VERIFIED** (`FloatingAIAssistant.jsx` excludes `/agent`; `tests/e2e/test_e2e_workflows.py` passes at `375×812`).
- **Affected Files:** `frontend/src/components/FloatingAIAssistant.jsx`, `frontend/src/pages/AgentAssistantPage.jsx`
- **Root Cause:** `FloatingAIAssistant` renders a fixed button (`fixed bottom-4 right-4 z-40`) on all authenticated non-public routes, including `/agent`. On `375×812` mobile, `AgentAssistantPage`'s bottom-right `Send` button sits directly underneath that fixed FAB, causing `<div class="fixed bottom-4 right-4 ...">` to intercept pointer events (`TimeoutError`).
- **Recommended Fix:** Hide `FloatingAIAssistant` on `/agent` (add `'/agent'` to `PUBLIC_PATHS` or a `HIDDEN_PATHS` list in `FloatingAIAssistant.jsx`), or add bottom clearance above the FAB on mobile.

### BUG-002: Empty Docker, Docker Compose, and GitHub Actions Configuration
- **Severity:** High (for containerized deployment)
- **Status:** Open
- **Affected Files:** `docker-compose.yml` (0 bytes), `docker/` (empty), `.github/workflows/` (empty)
- **Root Cause:** Deployment and CI/CD files are placeholders with no content.
- **Recommended Fix:** Author `docker/backend.Dockerfile`, `docker/frontend.Dockerfile`, `docker-compose.yml` (with persistent volumes for `storage/seaguide.db` and `storage/chroma`), and `.github/workflows/ci.yml`.

---

## 2. Medium-Severity Issues

### BUG-003: Junior Software Engineer section missed in top-7 RAG slots (`QA_Q5`)
- **Severity:** Medium
- **Status:** **RESOLVED & VERIFIED** (`per_query_k = max(rag_top_k * 3, 12)` + `_rerank_eligible_chunks` section-title boost in `backend/app/ai/rag/pipeline.py`; `junior_engineer_section_matched: true` in `full_eval.py` and `test_ai_rag.py`).

### BUG-004: Meta-question `"What information is not available in the company knowledge base?"` matches document headers (`QA_Q10`)
- **Severity:** Medium
- **Status:** **RESOLVED & VERIFIED** (`_is_negative_meta_query` and `_has_sufficient_evidence` in `backend/app/ai/rag/pipeline.py`; `unsupported_refusal_accuracy: 1.0` (`5/5`) in `full_eval.py` and `test_ai_rag.py`).

---

## 3. Low-Severity & Environment Limitations

### ISSUE-005: Live Groq API Blocked in Sandbox
- **Severity:** Environment Limitation (**BLOCKED**)
- **Details:** Outbound HTTPS to Groq is blocked in the sandboxed terminal (`Connection error.`). Fallback excerpt mode (`used_fallback=True`) was verified instead.

### ISSUE-006: Windows ChromaDB File Handle Lock on Temp Cleanup (`WinError 32`)
- **Severity:** Low
- **Details:** Standalone scripts using `tempfile.TemporaryDirectory()` hit `PermissionError: [WinError 32]` on `data_level0.bin` at exit on Windows (Pytest's `tmp_path` handles this gracefully).

### ISSUE-007: Upstream `chromadb` Python 3.14 `DeprecationWarning`
- **Severity:** Low
- **Details:** `chromadb/telemetry/opentelemetry/__init__.py:128` emits `asyncio.iscoroutinefunction` deprecation warning on Python 3.14.
