# SeaGuide – Deployment Guide (Track 1)

- **Date:** 2026-12-17
- **Docker & CI/CD Status:** **DEFERRED** (Phase 6)

## Local Development Execution
1. **Backend:**
   ```powershell
   .\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```
2. **Demo Knowledge Ingestion (idempotent):**
   ```powershell
   $env:PYTHONPATH = "backend"
   .\backend\.venv\Scripts\python.exe -m app.ai.ingest_demo_knowledge
   ```
3. **Frontend:**
   ```powershell
   cd frontend
   npm run build
   npm run dev
   ```

## Deferred Tasks (Phase 6)
- `docker/backend.Dockerfile`, `docker/frontend.Dockerfile`, `docker-compose.yml`, persistent Docker volumes, container image builds, and `.github/workflows/` CI/CD are explicitly **DEFERRED** until post-testing sign-off.
