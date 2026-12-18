# SeaGuide – Authentication & User Management (Phase 4)

## Overview

Phase 4 adds JWT-based authentication, secure password hashing, role-based access control foundations, and a React authentication UI while preserving all Phase 1–3 database and API functionality.

## Architecture

### Backend (`backend/app/`)
- **`core/config.py`**: Loads `SECRET_KEY`, `ALGORITHM` (`HS256`), `ACCESS_TOKEN_EXPIRE_MINUTES` (`30`), `COOKIE_SECURE`, and `CORS_ORIGINS` from environment variables / `.env`. In `production`, `SECRET_KEY` is required via environment variable.
- **`core/security.py`**:
  - `hash_password` / `verify_password`: Uses `bcrypt` (`gensalt()` + `hashpw` / `checkpw`) so plain-text passwords are never stored.
  - `create_access_token` / `decode_access_token`: Signs and validates JWTs (`sub`, `role`, `iat`, `exp`) using `python-jose`.
  - `generate_csrf_token`: Generates random tokens for double-submit CSRF cookie protection.
- **`models/user.py`**: Defines `UserRole` (`Employee`, `HR`, `Admin`) and the `User` ORM model (`users` table).
- **`modules/auth/schemas.py`**: Pydantic request/response schemas (`UserRegisterRequest`, `UserLoginRequest`, `UserResponse`, `AuthResponse`). `UserResponse` never includes `hashed_password`, and `UserRegisterRequest` ignores any extra fields (such as `role`).
- **`modules/auth/service.py`**: Handles registration (enforcing unique email and `UserRole.EMPLOYEE` default) and credential verification.
- **`modules/auth/dependencies.py`**:
  - `get_current_user`: Validates JWT from either `Authorization: Bearer <token>` or the `HttpOnly` cookie `seaguide_access_token`.
  - `require_roles(*allowed_roles)`: Reusable RBAC dependency factory returning `403 Forbidden` if `current_user.role` is not permitted.
  - `verify_csrf_for_cookie_auth`: Enforces matching `X-CSRF-Token` header and `seaguide_csrf_token` cookie on state-changing cookie-authenticated requests.
- **`modules/auth/router.py`**: Exposes `/api/auth/*` endpoints.

### Frontend (`frontend/src/`)
- **`services/api.js`**: Axios instance with `withCredentials: true`, automatic `X-CSRF-Token` header injection for mutating requests, and global `401` unauthorized handling. Access tokens are **not** stored in `localStorage`.
- **`services/authService.js`**: API calls for `registerUser`, `loginUser`, `logoutUser`, and `fetchCurrentUser`.
- **`context/AuthContext.jsx`**: Manages `user`, `loading`, and `isAuthenticated` in React state and restores sessions via `GET /api/auth/me` using the `HttpOnly` cookie.
- **`components/ProtectedRoute.jsx`**: Redirects unauthenticated users to `/login`.
- **`pages/LoginPage.jsx` & `pages/RegisterPage.jsx`**: Tailwind CSS forms with validation, loading states, and error handling.

## Workflows

### Registration Workflow
1. User submits `full_name`, `email`, and `password` (minimum 8 characters) to `POST /api/auth/register`.
2. Backend normalizes email to lowercase, checks uniqueness (`409 Conflict` on duplicate), hashes the password with `bcrypt`, and creates the user with `role = Employee`.
3. Returns `201 Created` with `UserResponse` (no password hash).

### Login Workflow
1. User submits `email` and `password` to `POST /api/auth/login`.
2. Backend verifies credentials (`401 Unauthorized` on mismatch) and issues a signed JWT.
3. Backend sets `seaguide_access_token` (`HttpOnly`, `SameSite=Lax`) and `seaguide_csrf_token` (`SameSite=Lax`) cookies, and returns `AuthResponse`.

## API Endpoints

| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/auth/register` | Public | Register a new `Employee` account (`201`) |
| `POST` | `/api/auth/login` | Public | Authenticate user, issue JWT + cookies (`200`) |
| `POST` | `/api/auth/logout` | Cookie + CSRF / Public | Clear auth and CSRF cookies (`200`) |
| `GET` | `/api/auth/me` | JWT (Cookie or Bearer) | Return current authenticated user (`200`) |

## User Roles
- `Employee` (default for all public registrations)
- `HR`
- `Admin`

Public registration cannot assign `HR` or `Admin` roles.

## Initial HR / Admin Account Setup (One-Time Bootstrap)

SeaGuide provides a secure one-time CLI command in `backend/app/modules/auth/bootstrap.py` to create the first `Admin` or `HR` account without exposing any public privileged registration endpoint.

### Interactive Setup (Recommended)
Run from the `backend/` directory:
```powershell
cd backend
.\.venv\Scripts\python.exe -m app.modules.auth.bootstrap
```
You will be prompted for the full name, email, role (`Admin` or `HR`), and a hidden password (via `getpass`).

### Non-Interactive Setup (Environment Variables)
Set temporary environment variables in your shell session (never commit them):
- `SEAGUIDE_INIT_ADMIN_NAME`
- `SEAGUIDE_INIT_ADMIN_EMAIL`
- `SEAGUIDE_INIT_ADMIN_PASSWORD`
- `SEAGUIDE_INIT_ADMIN_ROLE` (`Admin` or `HR`)

Then run `.\.venv\Scripts\python.exe -m app.modules.auth.bootstrap`.

### Security Guarantees
- If any `HR` or `Admin` account already exists in the database, the bootstrap command refuses to create another one.
- Passwords are hashed with `bcrypt` and are never printed or logged.
- Once created, sign in at `/login` in the React frontend to access HR Learning, HR AI Quiz, HR Attendance, and HR Timesheet dashboards.

## Predefined HR Account Provisioning (Up to 2 HR Users)

To provision one or two company HR accounts without weakening the one-time Admin bootstrap:

```powershell
cd backend
.\.venv\Scripts\python.exe -m app.modules.auth.provision_hr
```

- Supports interactive hidden password input (`getpass`) or environment variables (`SEAGUIDE_HR1_NAME`, `SEAGUIDE_HR1_EMAIL`, `SEAGUIDE_HR1_PASSWORD`, and optional `SEAGUIDE_HR2_*`).
- Enforces a maximum of 2 predefined HR accounts.
- Idempotent: existing HR accounts are preserved (`already_exists`) without overwriting passwords, and emails belonging to other roles are flagged as `requires_admin_review`.

## Role-Based Login & Responsive Dashboards

- **`/login`** presents **Employee**, **HR**, and **Admin** role cards, email/password inputs, and a show/hide password toggle.
- After `POST /api/auth/login` authenticates credentials, the frontend verifies that the backend-returned `user.role` matches the selected card (logging out and showing a role-mismatch error if not).
- **Redirection:**
  - `Employee` -> `/learning`
  - `HR` -> `/hr/learning`
  - `Admin` -> `/admin` (Admin Dashboard backed by `GET /api/auth/admin/users`)
- **Responsive Navigation:** `Navbar.jsx` provides a desktop top bar and a collapsible mobile/tablet drawer (`< 1024px`) with role-specific links and zero horizontal overflow.

## Environment Variables

See `.env.example`:
- `APP_ENV` (e.g. `development` or `production`)
- `SECRET_KEY` (required in production; used to sign/verify JWTs)
- `ALGORITHM` (default `HS256`)
- `ACCESS_TOKEN_EXPIRE_MINUTES` (default `30`)
- `DATABASE_URL` (default `sqlite:///./storage/seaguide.db`)
- `VITE_API_BASE_URL` (default `http://localhost:8000`)

## Running & Testing

### Backend Tests
```powershell
.\backend\.venv\Scripts\python.exe -m pytest tests\backend -v
```

### Frontend Lint & Build
```powershell
cd frontend
npm run lint
npm run build
```
