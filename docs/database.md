# SeaGuide – Database Integration (Phase 3)

## Overview

SeaGuide uses **SQLite** as its initial relational database, **SQLAlchemy 2.x** as the ORM, and **Pydantic** (`pydantic` / `pydantic-settings`) for configuration and data validation. The database file is persisted under `storage/seaguide.db`.

## Database Setup

1. Activate the backend virtual environment:
   ```powershell
   .\backend\.venv\Scripts\Activate.ps1
   ```
2. Install backend dependencies (if not already installed):
   ```powershell
   pip install -r backend\requirements.txt
   ```
3. Optional: configure `DATABASE_URL` in a root `.env` file (see `.env.example`):
   ```env
   DATABASE_URL=sqlite:///./storage/seaguide.db
   ```
   If `.env` is omitted, the application defaults to `sqlite:///<PROJECT_ROOT>/storage/seaguide.db`.

## Configuration & Architecture

- **`backend/app/core/config.py`**: Defines `Settings` using `pydantic-settings` (`BaseSettings`) and `get_settings()` (cached with `@lru_cache`). Resolves `PROJECT_ROOT` (`SeaGuide/`) and loads `.env` if present.
- **`backend/app/db/base.py`**: Defines the SQLAlchemy 2.x `DeclarativeBase` class `Base` inherited by all ORM models.
- **`backend/app/db/session.py`**:
  - Resolves relative SQLite paths against `PROJECT_ROOT` and creates the parent directory (`storage/`) before connecting.
  - Configures `create_engine` with `connect_args={"check_same_thread": False}` for SQLite.
  - Defines `SessionLocal` (`sessionmaker(autocommit=False, autoflush=False, bind=engine, class_=Session)`).
  - Provides the FastAPI dependency `get_db()` which yields a `Session` and guarantees `db.close()` in a `finally` block.
- **`backend/app/db/init_db.py`**: Imports `app.models` so all ORM models register with `Base.metadata`, then calls `Base.metadata.create_all(bind=...)` (idempotent; avoids duplicate tables).
- **`backend/app/main.py`**: Uses a FastAPI `lifespan` context manager to run `init_db()` on application startup while keeping initialization separate from route handlers and preserving the `GET /` root endpoint.

## Employee Model & Schemas

Defined in `backend/app/models/employee.py` (`employees` table):

| Column | Type | Constraints / Default | Description |
| :--- | :--- | :--- | :--- |
| `id` | `Integer` | Primary key, indexed | Internal surrogate key |
| `employee_id` | `String(50)` | Unique, not null, indexed | Unique employee identifier |
| `full_name` | `String(120)` | Not null | Employee full name |
| `email` | `String(255)` | Unique, not null, indexed | Unique email address |
| `department` | `String(100)` | Not null | Department name |
| `is_active` | `Boolean` | Not null, default `True` | Active employment status |
| `created_at` | `DateTime(timezone=True)` | Not null, UTC default & `func.now()` | Record creation timestamp |

Pydantic validation schemas are defined in `backend/app/schemas/employee.py` (`EmployeeBase`, `EmployeeCreate`, `EmployeeRead` with `from_attributes=True`).

## Running Database Tests

Tests are located in `tests/backend/test_database.py` and use an isolated temporary SQLite database via pytest's `tmp_path` fixture so `storage/seaguide.db` is never polluted.

Run the test suite from the project root:

```powershell
.\backend\.venv\Scripts\python.exe -m pytest tests\backend\test_database.py -v
```

Verified behaviors:
- SQLite connection succeeds (`SELECT 1`).
- `employees` table is created and `init_db()` is idempotent.
- `employees` table contains all expected columns.
- Employee records can be inserted, queried, and validated with Pydantic.
- Unique constraints on `employee_id` and `email` raise `IntegrityError` on duplicates.
- `get_db()` closes the SQLAlchemy session after use.
- FastAPI `GET /` root endpoint works with `lifespan` startup.

## AI Agent Conversation Persistence Models

Defined in `backend/app/agents/models.py` and registered in `backend/app/models/__init__.py`:

- **`agent_conversations` (`AgentConversation`):** `id` (PK), `user_id` (FK `users.id` CASCADE, indexed), `title`, `session_id` (unique, indexed), `created_at` (UTC), `updated_at` (UTC, indexed).
- **`agent_messages` (`AgentMessage`):** `id` (PK), `conversation_id` (FK `agent_conversations.id` CASCADE, indexed), `user_id` (FK `users.id` CASCADE, indexed), `role` (`user`/`assistant`), `content`, `message_type`, `tool_name` (nullable), `tool_result` (nullable, sanitized JSON), `confirmation_required`, `used_fallback`, `created_at` (UTC, indexed).
