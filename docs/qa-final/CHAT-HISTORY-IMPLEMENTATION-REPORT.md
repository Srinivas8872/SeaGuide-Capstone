# SeaGuide – Persistent AI Agent Chat History & Delete Conversation Report

- **Date:** 2026-12-17
- **Status:** **COMPLETE & VERIFIED**

## 1. Database Changes
- **`backend/app/agents/models.py`** (registered in `backend/app/models/__init__.py` for `init_db()`):
  - **`agent_conversations` (`AgentConversation`):** `id` (PK), `user_id` (FK `users.id` CASCADE, indexed), `title` (`New Conversation` default, auto-derived from first message), `session_id` (unique, indexed, server-generated `conv-<uuid>`), `created_at` (UTC), `updated_at` (UTC, indexed).
  - **`agent_messages` (`AgentMessage`):** `id` (PK), `conversation_id` (FK `agent_conversations.id` CASCADE, indexed), `user_id` (FK `users.id` CASCADE, indexed), `role` (`user`/`assistant`), `content`, `message_type` (`text`/`confirmation`/`blocked`), `tool_name`, `tool_result` (JSON, sanitized & secret-redacted), `confirmation_required`, `used_fallback`, `created_at` (UTC, indexed).

## 2. Backend API Endpoints (`backend/app/api/agent.py`)
- `POST /api/agent/conversations` (`201 Created`) — Creates a new persistent conversation with a server-generated `session_id`.
- `GET /api/agent/conversations` — Lists the authenticated user's conversations (`limit`/`offset` pagination, latest `updated_at` first, `message_count`, `last_message_preview`).
- `GET /api/agent/conversations/{conversation_id}` — Returns an owned conversation and its chronological messages.
- `DELETE /api/agent/conversations/{conversation_id}` (`204 No Content`) — Permanently deletes an owned conversation, cascades messages, and clears `ConversationMemoryStore`.
- `POST /api/agent/chat` — Extended with optional `conversation_id`; validates ownership, hydrates LangGraph `history_override` from SQLite, executes the existing LangGraph + FastMCP workflow, and persists user/assistant turns.

## 3. Memory Integration
- `SeaGuideAgent.chat()` (`backend/app/agents/agent.py`) accepts `history_override` populated via `build_langgraph_history(conv)` from persisted `AgentMessage`s, ensuring reopened conversations retain context across browser refreshes and backend restarts without mixing sessions or duplicating turns.

## 4. Frontend Changes (`frontend/src/`)
- **`services/agentService.js`:** Added `createAgentConversation`, `fetchAgentConversations`, `fetchAgentConversationDetail`, `deleteAgentConversation`, and `conversationId` support in `sendAgentMessage`.
- **`components/Icons.jsx`:** Added `TrashIcon`.
- **`pages/AgentAssistantPage.jsx`:**
  - Added collapsible left-side conversation history sidebar on desktop (`lg+`) and mobile/tablet drawer (`Open conversation history`).
  - Integrated `New Chat`, opening previous conversations in chronological order (preserving Markdown, `Used: <tool>` badges, `View JSON`, `Copy JSON`), `Asia/Kolkata` timestamps (`formatISTDateTime`), and a `Delete conversation?` confirmation modal (`Cancel` / `Delete Conversation`).
  - Preserved `BUG-001` fix (`FloatingAIAssistant` remains hidden on `/agent`).

## 5. Security Controls
- All conversation endpoints enforce `get_current_user` (JWT/cookie) and `verify_csrf_for_cookie_auth` on mutations.
- Ownership is strictly validated (`AgentConversation.user_id == current_user.id`); unauthorized or missing IDs return `404 Not Found` without revealing existence.
- Frontend-supplied `session_id` and `user_id` are never trusted for persistent conversations.
- `sanitize_persisted_tool_result()` strips sensitive keys and redacts `gsk_...` / `Bearer ...` patterns before DB persistence.

## 6. Tests Executed & Results
- **Backend Pytest (`backend\.venv\Scripts\python.exe -m pytest tests/backend -v`):** **58 passed** (`139.66s`), including `test_agent_persistent_conversations_isolation_restart_and_deletion`.
- **Frontend Vitest (`npm run test -- --run`):** **11 passed** (`SeaGuideUI.test.jsx`).
- **Frontend ESLint (`npm run lint`):** **PASS** (0 errors).
- **Frontend Vite Production Build (`npm run build`):** **PASS**.
- **Playwright E2E (`tests/e2e/test_e2e_workflows.py`):** **1 passed** (`87.17s`), verifying mobile `375×812` & desktop `1366×768` reload persistence, reopen & continue, delete confirmation (Cancel + Confirm), and cross-user isolation.

## 7. Known Issues
- Live Groq API inference remains blocked in the sandboxed terminal due to outbound network restrictions; deterministic fallback was exercised in automated tests.
