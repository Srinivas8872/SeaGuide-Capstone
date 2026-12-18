# SeaGuide – Employee Learning Management Module (Phase 5A)

## Overview

Phase 5A implements the Employee Learning Management module using the existing FastAPI + SQLAlchemy 2.x + SQLite backend and React + Vite + Tailwind CSS + React Router + Axios frontend.

## Architecture & Database Models

Models are defined in `backend/app/modules/learning/models.py` and registered in `backend/app/models/__init__.py`:

- **`LearningModule`** (`learning_modules`): `id`, `title`, `description`, `learning_objectives` (JSON list), `passing_score` (default `70`), `is_published`, `is_public_to_all`, `created_by`, timestamps.
- **`LearningStage`** (`learning_stages`): Sequential `theory` (`order_index=1`) and `hands_on` (`order_index=2`) stages per module (`UniqueConstraint(module_id, stage_type)`).
- **`ModuleAssignment`** (`module_assignments`): Assigns a module to an employee user (`UniqueConstraint(module_id, employee_id)`).
- **`LearningProgress`** (`learning_progress`): Tracks `theory_completed`, `hands_on_completed`, `quiz_passed`, `best_score`, `is_completed`, and completion timestamps (`UniqueConstraint(module_id, employee_id)`).
- **`Quiz`** (`quizzes`): One-to-one assessment per module with `allow_retakes` (default `True`).
- **`QuizQuestion`** (`quiz_questions`) & **`QuizOption`** (`quiz_options`): Multiple-choice questions, explanations, and options (`is_correct` is never exposed to employees).
- **`QuizAttempt`** (`quiz_attempts`) & **`QuizAnswer`** (`quiz_answers`): Stores each employee attempt, backend-computed `score`, `passed` flag, and selected answers.

## Workflows

### Employee Learning Workflow
1. View assigned (and public published) modules on `/learning`.
2. Open a module (`/learning/modules/:id`) to inspect description, learning objectives, and stage status.
3. Read **Theory** (`/theory`) and mark it completed.
4. Access **Hands-on** (`/hands-on`) — locked (`403 Forbidden`) until Theory is completed — and mark it completed.
5. Attempt **Quiz** (`/quiz`) — locked (`403 Forbidden`) until Theory and Hands-on are completed.
6. Submit answers to the backend; the server computes `score`, evaluates against `passing_score`, stores the attempt, and marks the module `is_completed = True` only when `score >= passing_score`.
7. View scores, feedback, and attempt history on `/results`, and retake the quiz when `allow_retakes` is enabled.

### HR / Admin Workflow
1. Manage modules on `/hr/learning` (draft/published status, assigned/completed counts).
2. Create or edit modules (`/hr/learning/new`, `/hr/learning/:id/edit`), including Theory, Hands-on, passing threshold, and manual Quiz questions/options.
3. Assign modules to employees (`/hr/learning/:id/assign`).
4. Review employee progress, best scores, attempt counts, and completion status in the HR Progress Overview table.

## API Endpoints (`/api/learning`)

### HR / Admin (`require_roles(UserRole.HR, UserRole.ADMIN)`)
- `POST /api/learning/modules` — Create module, stages, and optional quiz (`201`).
- `GET /api/learning/hr/modules` — List all modules with assignment/completion counts.
- `GET /api/learning/hr/modules/{module_id}` — Get full module detail including quiz answer keys.
- `PUT /api/learning/modules/{module_id}` — Update module, stages, or quiz.
- `POST /api/learning/modules/{module_id}/assign` — Assign module to employee IDs.
- `GET /api/learning/hr/employees` — List registered employees for assignment.
- `GET /api/learning/hr/reports` — View HR employee progress and quiz report.
- `GET /api/learning/hr/employees/{employee_id}/results` — View an individual employee's assigned modules, stage progress, scores, and quiz attempts.
- `GET /api/learning/hr/employees/{employee_id}/modules/{module_id}/attempts` — View all quiz attempts for a selected employee and module.
- `GET /api/learning/hr/employees/{employee_id}/attempts/{attempt_id}` — View question-wise answers, selected vs correct options, score, pass/fail status, and feedback for a single attempt.

### Employee & Authenticated (`get_current_user`)
- `GET /api/learning/modules/published` — List accessible published modules.
- `GET /api/learning/modules/assigned` — List assigned (and public published) modules with progress.
- `GET /api/learning/progress` — Overall completed vs pending module summary.
- `GET /api/learning/modules/{module_id}` — Module overview and progress.
- `GET /api/learning/modules/{module_id}/theory` — Fetch Theory content.
- `GET /api/learning/modules/{module_id}/hands-on` — Fetch Hands-on content (requires Theory completed).
- `POST /api/learning/modules/{module_id}/stages/{stage_type}/complete` — Mark `theory` or `hands_on` completed.
- `GET /api/learning/modules/{module_id}/quiz` — Fetch quiz questions/options (without `is_correct`).
- `POST /api/learning/modules/{module_id}/quiz/submit` — Submit answers and evaluate score on backend.
- `GET /api/learning/modules/{module_id}/quiz/results` — View current user's quiz attempts and feedback.

## Running & Testing

### Backend Tests (Database + Auth + Learning)
```powershell
.\backend\.venv\Scripts\python.exe -m pytest tests\backend -v
```

### Frontend Lint & Build
```powershell
cd frontend
npm run lint
npm run build
```
