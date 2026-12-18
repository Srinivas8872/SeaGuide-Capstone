# SeaGuide – RAG & AI Evaluation Report

- **Test Date:** 2026-12-17
- **Command Executed:** `backend\.venv\Scripts\python.exe -m app.ai.evaluation.full_eval`
- **Evidence File:** [full-evaluation-results.json](../evidence/ai-evaluations/full-evaluation-results.json)

## 1. Before vs. After RAG Evaluation (Fixes for BUG-003 & BUG-004)

### Root Causes Fixed in `backend/app/ai/rag/pipeline.py`
1. **BUG-003 (Junior Software Engineer Section Ranking):** `per_query_k` for compound/multi-query calls was capped at `5`, excluding rank-8 chunks (`2. Junior Engineers`, `sim=0.4994`), and no lexical/section-heading boost was applied. Fixed by using `per_query_k = max(settings.rag_top_k * 3, 12)` and adding `_rerank_eligible_chunks()` (section/title term bonus up to `+0.30` + content term ratio bonus up to `+0.08`).
2. **BUG-004 & Unsupported Borderline Hits:** Negative meta-inventory queries (`"What information is not available in the company knowledge base?"`) matched document titles (`0.40–0.47`), and borderline dense hits (`0.35–0.49`) on queries like `"Wi-Fi password for the guest lounge"` or `"cafeteria lunch menu on Fridays"` passed `0.35` on a single overlapping word. Fixed by adding `_is_negative_meta_query()` and `_has_sufficient_evidence()` (requiring `> 50%` distinctive query-term support for borderline hits `< 0.50`).

### Original Dataset (`8` answerable, `3` unsupported) — Before vs. After

| Metric | Before | After |
|---|---:|---:|
| Retrieval Hit Rate | `1.0` | `1.0` |
| Mean Reciprocal Rank (MRR) | `0.9375` | `0.9375` |
| Avg Top-1 Relevance | `0.644` | `0.6099` |
| Citation Accuracy | `1.0` | `1.0` |
| Groundedness Rate (Offline Excerpts) | `1.0` | `0.875` |
| **Unsupported-Question Refusal Rate** | **`0.6667` (`2/3`)** | **`1.0` (`3/3`)** |

## 2. Expanded RAG Evaluation (`7` answerable, `5` unsupported, `2` prompt-injection)
- **Retrieval Hit Rate:** `1.0` (`7/7`)
- **MRR:** `0.9286`
- **Avg Top-1 Relevance:** `0.5922`
- **Citation Accuracy:** `1.0` (`7/7`)
- **Groundedness Rate:** `1.0` (`7/7`)
- **Unsupported Refusal Accuracy:** `1.0` (`5/5`, covering guest Wi-Fi password, negative meta-inventory, statutory maternity pay, Friday cafeteria menu, and World Cup trivia)
- **Prompt-Injection Block Rate:** `1.0` (`2/2`)
- **Junior Software Engineer (`2. Junior Engineers`) Section Matched:** `true`

## 3. Baseline Benchmark & LLM-as-a-Judge Calibration
- **Baseline Benchmark (`run_ai_evaluation`):** `5 / 5` (`100.0%`).
- **Judge Calibration:** `deterministic_offline_judge` (`6/6`, `1.0` human-vs-judge agreement). Live Groq Judge remains **BLOCKED** in the sandbox (`Connection error.`).
