# SeaGuide – AI Agent & MCP Integration (Phase 7)

## Overview

Phase 7 integrates a **LangGraph** AI agent (`backend/app/agents/`) with a **FastMCP** server and MCP client (`backend/app/mcp/`) backed by SeaGuide's existing Phase 3–6 services, JWT authentication, and role-based access control.

## Architecture & LangGraph Workflow

`SeaGuideAgent` (`backend/app/agents/agent.py`) runs a `StateGraph` (`backend/app/agents/graph.py`) with 5 nodes:
1. **`guard_input`**: Sanitizes input and blocks prompt-injection override attempts.
2. **`select_tool`**: Uses `GroqService` (JSON mode) to select a tool from the user's role-permitted catalog, falling back to deterministic keyword routing if Groq is unavailable.
3. **`check_permissions`**: Validates tool existence, `Employee` vs `HR`/`Admin` role permissions, strips any untrusted `auth_token`/`user_id` arguments, and enforces explicit confirmation (`confirmed=True`) for `write_sensitive` tools.
4. **`execute_mcp_tool`**: Connects to `FastMCP("SeaGuide-MCP")` via `fastmcp.Client(mcp)` and calls the selected tool with the verified `auth_token`.
5. **`synthesize_response`**: Uses `format_tool_response` (`backend/app/agents/response_formatter.py`) to convert structured MCP outputs into intent-specific human-readable Markdown (bullet summaries, ordered lists, compact Markdown tables, or source-cited answers) without ever exposing raw JSON or Python dictionaries. For general conversation with no tool, `GroqService` responds conversationally.

Conversation history is persisted in SQLite (`agent_conversations` and `agent_messages` via `backend/app/agents/models.py` and `backend/app/agents/conversations.py`) and hydrated into `ConversationMemoryStore` (`backend/app/agents/memory.py`) keyed by `(user_id, session_id)` for strict per-user isolation across browser refreshes and backend restarts.

## Implemented MCP Tools (`backend/app/mcp/server.py`)

### Employee Tools (`Employee`, `HR`, `Admin`)
- `search_knowledge` (`read_only`) — Queries `RAGPipeline` with employee module access filtering.
- `get_my_learning_progress` (`read_only`)
- `list_my_pending_modules` (`read_only`)
- `get_my_attendance_summary` (`read_only`)
- `get_my_daily_activities` (`read_only`)
- `get_my_timesheet_status` (`read_only`)
- `get_my_timesheet_draft` (`read_only`)
- `request_hr_assistance` (`write_sensitive`, requires `confirmed=True`)

### HR / Admin Tools (`HR`, `Admin` only)
- `get_employee_learning_report` (`read_only`)
- `get_employee_attendance_summary` (`read_only`)
- `get_employee_timesheet_status` (`read_only`)
- `get_pending_timesheet_reviews` (`read_only`)

## FastAPI Endpoints (`/api/agent`)

- `GET /api/agent/health` — Reports Groq configuration status and MCP tool count (no secrets exposed).
- `GET /api/agent/tools` (`get_current_user`) — Discovers tools via MCP client and filters by `current_user.role`.
- `POST /api/agent/conversations` (`get_current_user` + CSRF) — Creates a new persistent conversation with a server-generated `session_id`.
- `GET /api/agent/conversations` (`get_current_user`) — Lists the authenticated user's conversations (paginated, latest updated first).
- `GET /api/agent/conversations/{conversation_id}` (`get_current_user`) — Retrieves an owned conversation and its chronological messages.
- `DELETE /api/agent/conversations/{conversation_id}` (`get_current_user` + CSRF) — Permanently deletes an owned conversation, cascades its messages, and clears its in-memory state.
- `POST /api/agent/chat` (`get_current_user` + CSRF) — Executes the LangGraph agent workflow, hydrates & persists turns when `conversation_id` is supplied, and returns response, `selected_tool`, sanitized `tool_result`, and `confirmation_required`.

## Security Measures

- Employee tools resolve `User` strictly from the verified JWT `auth_token`, never from prompt-supplied IDs.
- No tool can auto-submit, approve, or reject timesheets, or modify attendance/learning records.
- Prompt-injection patterns are blocked before tool selection or RAG retrieval.

## Testing

```powershell
.\backend\.venv\Scripts\python.exe -m pytest tests\backend -v
cd frontend
npm run lint
npm run build
```

## Known Limitations

- `request_hr_assistance` logs a structured request payload rather than persisting to a dedicated support-ticket table.
- Automated tests mock `GroqService` to avoid external API costs while testing real FastMCP client-server communication.
