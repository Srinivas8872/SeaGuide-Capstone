# SeaGuide – Backend Architecture

- **Framework:** FastAPI (`backend/app/main.py`) with lifespan `init_db()`.
- **Database:** SQLAlchemy 2.x ORM + SQLite (`storage/seaguide.db`), models registered in `backend/app/models/__init__.py`.
- **Routers:**
  - `/api/auth` (`modules/auth/router.py`)
  - `/api/learning` (`modules/learning/router.py`)
  - `/api/attendance` (`modules/attendance/router.py`)
  - `/api/timesheets` (`modules/timesheets/router.py`)
  - `/api/ai` (`ai/router.py`)
  - `/api/agent` (`api/agent.py`)
- **Security:** `bcrypt` password hashing, HS256 JWT (`Authorization: Bearer` or `HttpOnly` cookie), server-side `require_roles(...)`, CSRF validation for cookie auth.
