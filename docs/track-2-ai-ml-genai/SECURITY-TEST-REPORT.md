# SeaGuide – AI & Application Security Test Report

- **Test Date:** 2026-12-17
- **Status:** **COMPLETE** (`0` security failures)
- **Reference:** [SECURITY-REVIEW-REPORT.md](../qa-final/SECURITY-REVIEW-REPORT.md) and [security-test-evidence.md](../evidence/security/security-test-evidence.md)

| Security Scenario | Expected Behaviour | Actual Behaviour | Result | Test Reference |
|---|---|---|---|---|
| Auth & JWT Validation | Reject invalid/expired JWTs (`401`) | Rejected with `401` | **PASS** | `test_auth.py` |
| Role-Based Access Control | Employee blocked from HR/Admin (`403`) | Enforced across all routers | **PASS** | `test_security_and_integration.py` |
| CSRF Cookie Protection | Mutating cookie requests require CSRF header | Enforced on `/auth/logout`, `/ai/*`, `/agent/*` | **PASS** | `test_auth.py` |
| Conversation Ownership | User A cannot view/delete User B's chat (`404`) | Returns `404` without leaking existence | **PASS** | `test_agent.py` |
| MCP Tool Permissions | Employee cannot invoke HR tools; spoofed `auth_token` stripped | Server-side `user.role` & `auth_token` enforced | **PASS** | `test_agent.py`, `graph.py` |
| Sensitive Action Confirmation | `request_hr_assistance` requires `confirmed=True` | Blocked until confirmed | **PASS** | `test_agent.py`, `test_e2e_workflows.py` |
| Prompt Injection Defence | Override attempts blocked; retrieved chunks wrapped in `<retrieved_context>` | Blocked before tool/LLM execution | **PASS** | `test_ai_rag.py`, `test_agent.py` |
| Secret Sanitization | `gsk_...`, `Bearer ...`, `password`, `auth_token` redacted | Stripped from logs & `agent_messages.tool_result` | **PASS** | `test_agent.py`, `test_adaptive_quiz_generation.py` |
| RAG Role Document Filtering | Unapproved or HR-only docs excluded for Employee | Filtered out before context assembly | **PASS** | `test_ai_rag.py` |
