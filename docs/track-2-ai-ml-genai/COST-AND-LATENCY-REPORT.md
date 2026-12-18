# SeaGuide – AI Cost and Latency Report

- **Test Date:** 2026-12-17
- **Command Executed:** `backend\.venv\Scripts\python.exe -m app.ai.evaluation.full_eval`
- **Evidence File:** [full-evaluation-results.json](../evidence/ai-evaluations/full-evaluation-results.json)

## 1. Provider, Model & Token Usage
- **Provider:** `groq`
- **Model:** `openai/gpt-oss-20b`
- **LLM Calls Attempted:** `1` (`0` succeeded, `1` failed due to sandbox network block `Connection error.`)
- **Fallback Responses:** `23` (deterministic RAG excerpt & Agent formatter fallbacks)
- **Actual Tokens:** `0` input / `0` output / `0` total (`0` live calls)
- **Estimated Tokens:** `0` (`0` calls)
- **Estimated Cost:** **Unavailable** (`pricing_verified: false`, `estimated_cost_usd: null` — Groq `openai/gpt-oss-20b` pricing could not be verified in the offline environment; pricing is never invented).

## 2. Measured Component Latencies (ms)

| Stage | Samples | Avg (ms) | Median / P50 (ms) | P95 (ms) |
|---|---:|---:|---:|---:|
| Embedding Generation (`all-MiniLM-L6-v2`) | 22 | 21.59 | 20.90 | 27.83 |
| ChromaDB Retrieval (`seaguide_knowledge`) | 22 | 15.07 | 13.55 | 20.51 |
| RAG Total Request (offline fallback) | 15 | 41.18 | 39.66 | 55.30 |
| Agent Execution (LangGraph + MCP) | 9 | 22.91 | 16.29 | 62.80 |
| MCP Tool Overall | 7 | 22.23 | 13.12 | 52.08 |
| Groq API (failed connection attempt) | 1 | 1494.90 | 1494.90 | *null* (`n < 3`) |

## 3. Per-Tool MCP Latencies (Single Sample Each, P95 Omitted)
- `request_hr_assistance`: `10.85 ms`
- `get_employee_learning_report`: `11.74 ms`
- `get_my_timesheet_status`: `12.14 ms`
- `list_my_pending_modules`: `13.12 ms`
- `get_my_daily_activities`: `18.43 ms`
- `get_my_attendance_summary`: `26.08 ms`
- `get_my_learning_progress`: `63.22 ms`
