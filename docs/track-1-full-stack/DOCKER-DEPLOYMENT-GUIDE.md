# SeaGuide – Docker Deployment Guide

- **Date:** 2026-12-17
- **Compose File:** `docker-compose.yml`
- **Dockerfiles:** `docker/backend.Dockerfile`, `docker/frontend.Dockerfile`

---

## 1. Prerequisites
- Docker Engine (24+) and Docker Compose v2 (`docker compose`).
- A `.env` file at the project root copied from `.env.example` with a strong `SECRET_KEY` and your `GROQ_API_KEY`.

## 2. Environment Setup
```powershell
Copy-Item .env.example .env
# Edit .env to set SECRET_KEY and GROQ_API_KEY
```
Required variables:
- `SECRET_KEY` (required in production when `APP_ENV=production`)
- `GROQ_API_KEY` (for live Groq LLM synthesis; falls back to grounded excerpts if unconfigured)
- `VITE_API_BASE_URL` (default `http://localhost:8000` for browser access)
- `CORS_ORIGINS` (default `["http://localhost:5173"]`)

## 3. Image Build Commands
```powershell
docker compose build
```
Or build individually:
```powershell
docker build -f docker/backend.Dockerfile -t seaguide-backend:latest .
docker build -f docker/frontend.Dockerfile -t seaguide-frontend:latest .
```

## 4. Container Startup Commands
```powershell
docker compose up -d
docker compose ps
```
To ingest the fictional **Nexora Technologies** demo knowledge base into the running backend container (after creating an HR/Admin user):
```powershell
docker compose exec backend python -m app.ai.ingest_demo_knowledge
```

## 5. Application URLs
- **Frontend (React + Nginx):** `http://localhost:5173`
- **Backend API Root:** `http://localhost:8000/`
- **Backend Swagger UI:** `http://localhost:8000/docs`

## 6. Database and ChromaDB Persistence
`docker-compose.yml` mounts two persistent named volumes:
- `seaguide_sqlite` → `/app/storage/db` (`DATABASE_URL=sqlite:////app/storage/db/seaguide.db`)
- `seaguide_chroma` → `/app/storage/chroma` (`CHROMA_PERSIST_DIRECTORY=/app/storage/chroma`)

Data in both SQLite and ChromaDB survives `docker compose restart` and `docker compose down` (as long as `-v` is not passed).

## 7. Logs and Troubleshooting
```powershell
docker compose logs -f backend
docker compose logs -f frontend
docker inspect --format='{{json .State.Health}}' seaguide-backend
```
- **Cold start:** The backend healthcheck includes `start_period: 60s` to allow `torch`, `transformers`, `chromadb`, and `langgraph` imports to complete.
- **CORS / Cookies:** Ensure `VITE_API_BASE_URL` and `CORS_ORIGINS` use `http://localhost:8000` and `http://localhost:5173` respectively (never internal Docker hostnames like `backend:8000` from the browser).

## 8. Shutdown and Restart
```powershell
# Restart without losing volumes
docker compose restart

# Stop and remove containers while preserving persistent volumes
docker compose down
```

## 9. Safe Backup Guidance
Back up the SQLite and ChromaDB volumes while the backend is stopped (or using SQLite `.backup`):
```powershell
docker compose stop backend
docker run --rm -v seaguide_sqlite:/data -v "${PWD}\backups:/backup" alpine tar czf /backup/seaguide_sqlite.tar.gz -C /data .
docker run --rm -v seaguide_chroma:/data -v "${PWD}\backups:/backup" alpine tar czf /backup/seaguide_chroma.tar.gz -C /data .
docker compose start backend
```
