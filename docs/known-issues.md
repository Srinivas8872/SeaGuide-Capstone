# SeaGuide – Known Issues and Limitations

1. **Playwright Browser Binary:** `playwright install chromium` failed on this machine due to `ENOSPC` on drive `C:`. The E2E suite uses `channel="chrome"` (pre-installed Google Chrome) as a reliable workaround. Environments without Google Chrome installed must run `playwright install chromium` before running `tests/e2e/`.
2. **Vite Dev Server Command Lock (`vite:command-lock`):** Running `tests/e2e/test_e2e_workflows.py` while another Vite dev server is active on the same workspace requires `--bypass-lock` (already configured in `tests/e2e/test_e2e_workflows.py`).
3. **Cold-Start Import Latency:** Importing `app.main` loads `torch`, `transformers`, `chromadb`, and `langgraph`, which can take 20–40 seconds on cold start on Windows. E2E server readiness timeout is set to `60.0s` to accommodate this.
4. **Third-Party Deprecation Warning:** `chromadb/telemetry/opentelemetry/__init__.py` emits a Python 3.14 `DeprecationWarning` for `asyncio.iscoroutinefunction` (slated for removal in Python 3.16). This originates in the upstream `chromadb` package.
5. **Live Groq API Testing:** Automated tests mock Groq responses or use deterministic fallback (`GROQ_API_KEY="your-groq-api-key-here"`). Live Groq LLM quality and rate-limit behavior depend on a valid user-configured `GROQ_API_KEY` in `.env` and were not exercised in the automated CI suite.
