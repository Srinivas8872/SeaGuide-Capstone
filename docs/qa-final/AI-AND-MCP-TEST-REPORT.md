# AI Assistance, RAG, AI Agent, and MCP Test Report

- **Execution Date:** 2026-12-17

## 1. AI Assistance & RAG (`tests/backend/test_ai_rag.py` + Isolated Nexora QA)
- **Automated Backend RAG Suite:** **PASS** (`11/11` passed).
- **Live Groq API Completion:** **BLOCKED** inside sandbox (outbound network blocked; deterministic excerpt fallback `used_fallback=True` verified).
- **Isolated 10-Question Nexora Technologies QA (`qa_nexora_10.py`, `88` chunks indexed):**
  1. `"What is Nexora Technologies?"` → **PASS** (`demo-company-overview` Chunk 1 `0.7934`, Chunk 2 `0.7289`).
  2. `"What services does the company provide?"` → **PASS** (`demo-company-services` Chunk 1 `0.5021`, Chunk 3 `0.492`).
  3. `"Explain the organizational structure."` → **PASS** (`demo-organizational-structure` Chunk 1 `0.5497`, Chunk 2 `0.451`).
  4. `"Who is responsible for employee onboarding?"` → **PASS** (`demo-organizational-structure` Chunk 9 `0.7336`, `demo-employee-onboarding` Chunk 10 `0.6368`).
  5. `"What are the responsibilities of a junior software engineer?"` → **FAIL (Ranking Observation)**: Retrieved `demo-employee-responsibilities` (`1. Interns`, `4. Senior Engineers`, `5. Team Leads`), but `2. Junior Engineers` (`Chunk 6`) was not in the top-7 returned slots.
  6. `"What should a new employee complete during the first five days?"` → **PASS** (`demo-employee-onboarding` Chunk 9/10/2, `demo-organizational-structure` Chunk 9).
  7. `"What are the workplace guidelines?"` → **PASS** (`demo-workplace-guidelines` Chunk 11 `0.598`).
  8. `"How should an employee request leave?"` → **PASS** (`demo-workplace-guidelines` `3. Leave Requests and Approvals` Chunk 5 `0.5098`).
  9. `"How does the attendance process work?"` → **PASS** (`demo-workplace-guidelines` Chunk 4 `0.5314`, `demo-organizational-structure` Chunk 11 `0.4647`).
  10. `"What information is not available in the company knowledge base?"` → **FAIL (Meta-query phrasing)**: Matched document headers (`0.44–0.48`) because of the phrase `"company knowledge base"`; concrete out-of-scope queries (e.g., `"What is the cafeteria menu?"`) correctly returned `sufficient_context=False` in `test_ai_rag.py`.

## 2. AI Agent & MCP (`tests/backend/test_agent.py`, `test_mcp.py`, `test_response_formatter.py`)
- **Backend Agent & MCP Suite:** **PASS** (`4` agent tests + `1` MCP test + `4` formatter tests = `9/9` passed).
- **Verified Behaviors:**
  - `/api/agent/health` and FastMCP tool discovery (`discover_mcp_tools`).
  - Role-filtered tool exposure (Employee cannot invoke HR-only tools).
  - Server-side identity enforcement (spoofed tokens/IDs cannot override authenticated user).
  - Sensitive-action confirmation (`confirmation_required=True` before executing state-changing actions).
  - Prompt-injection blocking and `<retrieved_context>` boundary isolation.
  - Default Markdown formatting with optional `View JSON` / `Copy JSON` / `Text View`.
- **Browser E2E on `/agent`:** **FAIL** at `375×812` due to Floating AI Assistance FAB overlapping the Send button (see `RESPONSIVE-UI-REPORT.md` and `BUGS-AND-KNOWN-ISSUES.md`).
