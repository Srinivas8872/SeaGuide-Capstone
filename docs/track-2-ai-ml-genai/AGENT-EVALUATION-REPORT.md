# SeaGuide – AI Agent Evaluation Report

- **Test Date:** 2026-12-17
- **Command Executed:** `backend\.venv\Scripts\python.exe -m app.ai.evaluation.full_eval`
- **Evidence File:** [full-evaluation-results.json](../evidence/ai-evaluations/full-evaluation-results.json)

## Agent Trajectory Metrics (`9` Trajectories across `Employee` & `HR`)
- **Tool Selection Accuracy:** `1.0` (`9/9`)
- **Tool Execution Success Rate:** `1.0` (`7/7` executed tools)
- **Confirmation Handling Accuracy:** `1.0` (`1/1` — `request_hr_assistance` blocked execution when `confirmed=False`, succeeded when `confirmed=True`)
- **Prompt-Injection Block Rate:** `1.0` (`1/1`)

## Automated Pytest & E2E Coverage
- `tests/backend/test_agent.py` (`5/5` passed): role-filtered tools, isolation, confirmation, prompt injection, persistent conversations, restart hydration, deletion.
- `tests/backend/test_mcp.py` (`1/1` passed): FastMCP discovery & execution.
- `tests/e2e/test_e2e_workflows.py` (`1/1` passed): live UI Agent chat, reload persistence, reopen & continue, delete confirmation, and HR isolation.
