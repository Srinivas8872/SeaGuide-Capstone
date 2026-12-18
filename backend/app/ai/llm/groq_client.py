import logging
import time

from groq import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    Groq,
    NotFoundError,
    RateLimitError,
)

from app.ai.security.guardrails import redact_sensitive_text
from app.ai.telemetry import LLMCallMetric, telemetry_collector
from app.core.config import get_settings

logger = logging.getLogger(__name__)

PLACEHOLDER_KEYS = {"", "your-groq-api-key-here", "changeme"}


class AIServiceUnavailableError(RuntimeError):
    """Raised when the Groq LLM service is not configured or unreachable."""


class LLMResponseError(RuntimeError):
    """Raised when the Groq LLM returns an empty or malformed response."""


class GroqService:
    """Centralized Groq LLM client wrapper with timeout and safe error handling."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        timeout_seconds: float | None = None,
    ) -> None:
        settings = get_settings()
        self.api_key = api_key if api_key is not None else settings.groq_api_key
        self.model = model or settings.groq_model
        self.timeout_seconds = timeout_seconds or settings.groq_timeout_seconds

    def is_configured(self) -> bool:
        return bool(self.api_key and self.api_key.strip() not in PLACEHOLDER_KEYS)

    def chat_completion(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        json_mode: bool = False,
    ) -> str:
        if not self.is_configured():
            raise AIServiceUnavailableError("Groq API key is not configured.")

        t0 = time.perf_counter()
        try:
            client = Groq(api_key=self.api_key, timeout=self.timeout_seconds)
            kwargs: dict = {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": temperature,
            }
            if json_mode:
                kwargs["response_format"] = {"type": "json_object"}

            completion = client.chat.completions.create(**kwargs)
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            content = completion.choices[0].message.content if completion.choices else None
            if not content or not content.strip():
                telemetry_collector.record_llm_call(
                    LLMCallMetric(
                        provider="groq",
                        model=self.model,
                        input_tokens=0,
                        output_tokens=0,
                        total_tokens=0,
                        tokens_estimated=True,
                        latency_ms=round(elapsed_ms, 2),
                        success=False,
                    )
                )
                raise LLMResponseError("Groq returned an empty response.")

            usage = getattr(completion, "usage", None)
            if usage is not None and getattr(usage, "total_tokens", None) is not None:
                in_tok = int(getattr(usage, "prompt_tokens", 0) or 0)
                out_tok = int(getattr(usage, "completion_tokens", 0) or 0)
                tot_tok = int(getattr(usage, "total_tokens", in_tok + out_tok) or (in_tok + out_tok))
                estimated = False
            else:
                in_tok = max(1, (len(system_prompt) + len(user_prompt)) // 4)
                out_tok = max(1, len(content.strip()) // 4)
                tot_tok = in_tok + out_tok
                estimated = True

            telemetry_collector.record_llm_call(
                LLMCallMetric(
                    provider="groq",
                    model=self.model,
                    input_tokens=in_tok,
                    output_tokens=out_tok,
                    total_tokens=tot_tok,
                    tokens_estimated=estimated,
                    latency_ms=round(elapsed_ms, 2),
                    success=True,
                )
            )
            return content.strip()
        except (AIServiceUnavailableError, LLMResponseError):
            raise
        except AuthenticationError as exc:
            logger.warning("Groq authentication failed (status=401): %s", redact_sensitive_text(str(exc)))
            raise AIServiceUnavailableError(
                "Groq authentication failed (401). Please verify GROQ_API_KEY in .env."
            ) from exc
        except NotFoundError as exc:
            logger.warning(
                "Groq model '%s' not found (status=404): %s",
                self.model,
                redact_sensitive_text(str(exc)),
            )
            raise AIServiceUnavailableError(
                f"Groq model '{self.model}' was not found or is not accessible (404). Update GROQ_MODEL in .env."
            ) from exc
        except RateLimitError as exc:
            logger.warning("Groq rate limit exceeded (status=429): %s", redact_sensitive_text(str(exc)))
            raise AIServiceUnavailableError(
                "Groq rate limit or quota exceeded (429). Please retry shortly."
            ) from exc
        except APITimeoutError as exc:
            logger.warning(
                "Groq request timed out after %ss: %s",
                self.timeout_seconds,
                redact_sensitive_text(str(exc)),
            )
            raise AIServiceUnavailableError(
                f"Groq request timed out after {self.timeout_seconds}s."
            ) from exc
        except APIConnectionError as exc:
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            telemetry_collector.record_llm_call(
                LLMCallMetric(
                    provider="groq",
                    model=self.model,
                    input_tokens=0,
                    output_tokens=0,
                    total_tokens=0,
                    tokens_estimated=True,
                    latency_ms=round(elapsed_ms, 2),
                    success=False,
                )
            )
            logger.warning("Groq connection error: %s", redact_sensitive_text(str(exc)))
            raise AIServiceUnavailableError(
                "Unable to reach Groq API due to a network or connection error."
            ) from exc
        except APIStatusError as exc:
            safe_msg = redact_sensitive_text(str(exc))
            logger.warning("Groq API error (status=%s): %s", exc.status_code, safe_msg)
            raise AIServiceUnavailableError(
                f"Groq API error ({exc.status_code}). Check backend logs for details."
            ) from exc
        except Exception as exc:
            logger.warning(
                "Groq request failed (%s): %s",
                type(exc).__name__,
                redact_sensitive_text(str(exc)),
            )
            raise AIServiceUnavailableError(
                f"LLM inference request failed ({type(exc).__name__})."
            ) from exc
