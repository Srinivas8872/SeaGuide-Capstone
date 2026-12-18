from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import math
from threading import Lock
from typing import Any


@dataclass
class LLMCallMetric:
    provider: str
    model: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    tokens_estimated: bool
    latency_ms: float
    success: bool
    used_fallback: bool = False
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


def _percentile(sorted_vals: list[float], pct: float) -> float | None:
    if not sorted_vals:
        return None
    if len(sorted_vals) < 3 and pct >= 90:
        return None
    idx = (len(sorted_vals) - 1) * (pct / 100.0)
    lo = math.floor(idx)
    hi = math.ceil(idx)
    if lo == hi:
        return round(sorted_vals[lo], 2)
    return round(sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (idx - lo), 2)


def _latency_stats(values: list[float]) -> dict[str, Any]:
    if not values:
        return {"count": 0, "avg_ms": None, "p50_ms": None, "p95_ms": None}
    ordered = sorted(values)
    return {
        "count": len(ordered),
        "avg_ms": round(sum(ordered) / len(ordered), 2),
        "p50_ms": _percentile(ordered, 50),
        "p95_ms": _percentile(ordered, 95),
    }


class AITelemetryCollector:
    """Thread-safe in-memory collector for AI/ML latencies, token counts, and fallback metrics."""

    def __init__(self) -> None:
        self._lock = Lock()
        self.reset()

    def reset(self) -> None:
        with self._lock:
            self._llm_calls: list[LLMCallMetric] = []
            self._embedding_ms: list[float] = []
            self._retrieval_ms: list[float] = []
            self._rag_total_ms: list[float] = []
            self._agent_total_ms: list[float] = []
            self._mcp_tool_ms: dict[str, list[float]] = {}
            self._mcp_tool_success: int = 0
            self._mcp_tool_failed: int = 0
            self._permission_denied_count: int = 0
            self._confirmation_required_count: int = 0
            self._fallback_count: int = 0

    def record_llm_call(self, metric: LLMCallMetric) -> None:
        with self._lock:
            self._llm_calls.append(metric)

    def record_embedding_ms(self, ms: float) -> None:
        with self._lock:
            self._embedding_ms.append(round(ms, 2))

    def record_retrieval_ms(self, ms: float) -> None:
        with self._lock:
            self._retrieval_ms.append(round(ms, 2))

    def record_rag_total_ms(self, ms: float) -> None:
        with self._lock:
            self._rag_total_ms.append(round(ms, 2))

    def record_agent_total_ms(self, ms: float) -> None:
        with self._lock:
            self._agent_total_ms.append(round(ms, 2))

    def record_mcp_tool_ms(self, tool_name: str, ms: float, *, success: bool = True) -> None:
        with self._lock:
            self._mcp_tool_ms.setdefault(tool_name, []).append(round(ms, 2))
            if success:
                self._mcp_tool_success += 1
            else:
                self._mcp_tool_failed += 1

    def record_permission_denied(self) -> None:
        with self._lock:
            self._permission_denied_count += 1

    def record_confirmation_required(self) -> None:
        with self._lock:
            self._confirmation_required_count += 1

    def record_fallback(self) -> None:
        with self._lock:
            self._fallback_count += 1

    def get_summary(self, provider: str = "groq", model: str = "openai/gpt-oss-20b") -> dict[str, Any]:
        with self._lock:
            llm_calls = list(self._llm_calls)
            successful = [c for c in llm_calls if c.success]
            failed = [c for c in llm_calls if not c.success]
            actual_calls = [c for c in successful if not c.tokens_estimated]
            estimated_calls = [c for c in successful if c.tokens_estimated]

            all_mcp_ms = [ms for vals in self._mcp_tool_ms.values() for ms in vals]
            per_tool_stats = {
                name: _latency_stats(vals) for name, vals in sorted(self._mcp_tool_ms.items())
            }

            return {
                "provider": provider,
                "model": model,
                "requests": {
                    "llm_calls_total": len(llm_calls),
                    "llm_calls_succeeded": len(successful),
                    "llm_calls_failed": len(failed),
                    "fallback_responses": self._fallback_count,
                    "mcp_tool_calls": self._mcp_tool_success + self._mcp_tool_failed,
                    "mcp_tool_succeeded": self._mcp_tool_success,
                    "mcp_tool_failed": self._mcp_tool_failed,
                    "permission_denied_actions": self._permission_denied_count,
                    "confirmation_required_actions": self._confirmation_required_count,
                },
                "tokens": {
                    "actual": {
                        "calls": len(actual_calls),
                        "input_tokens": sum(c.input_tokens for c in actual_calls),
                        "output_tokens": sum(c.output_tokens for c in actual_calls),
                        "total_tokens": sum(c.total_tokens for c in actual_calls),
                    },
                    "estimated": {
                        "calls": len(estimated_calls),
                        "input_tokens": sum(c.input_tokens for c in estimated_calls),
                        "output_tokens": sum(c.output_tokens for c in estimated_calls),
                        "total_tokens": sum(c.total_tokens for c in estimated_calls),
                    },
                },
                "pricing": {
                    "pricing_verified": False,
                    "estimated_cost_usd": None,
                    "note": "Cost marked unavailable: Groq model pricing not verified in offline environment.",
                },
                "latencies_ms": {
                    "groq_api": _latency_stats([c.latency_ms for c in llm_calls]),
                    "embedding_generation": _latency_stats(list(self._embedding_ms)),
                    "chromadb_retrieval": _latency_stats(list(self._retrieval_ms)),
                    "rag_total_request": _latency_stats(list(self._rag_total_ms)),
                    "agent_execution": _latency_stats(list(self._agent_total_ms)),
                    "mcp_tool_overall": _latency_stats(all_mcp_ms),
                    "mcp_tool_by_name": per_tool_stats,
                },
                "recent_llm_calls": [asdict(c) for c in llm_calls[-10:]],
            }


telemetry_collector = AITelemetryCollector()
