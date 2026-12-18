from typing import Any

from app.agents.tool_registry import TOOL_CATALOG
from app.ai.security.guardrails import detect_prompt_injection, sanitize_untrusted_text
from app.mcp.schemas import ToolPermissionLevel

FORBIDDEN_UNTRUSTED_ARGS = {"auth_token", "user_id"}
SENSITIVE_OUTPUT_KEYS = {
    "auth_token",
    "access_token",
    "token",
    "password",
    "hashed_password",
    "secret",
    "secret_key",
    "api_key",
    "groq_api_key",
    "authorization",
    "csrf_token",
}


def sanitize_tool_result(data: Any) -> dict[str, Any] | None:
    """Recursively strip sensitive keys from tool output before exposing optional JSON view."""
    if not isinstance(data, dict) or not data:
        return None

    def _clean(value: Any) -> Any:
        if isinstance(value, dict):
            return {
                k: _clean(v)
                for k, v in value.items()
                if str(k).lower() not in SENSITIVE_OUTPUT_KEYS
            }
        if isinstance(value, list):
            return [_clean(item) for item in value]
        return value

    cleaned = _clean(data)
    return cleaned if cleaned else None


def check_user_message_safety(message: str) -> tuple[str, str | None]:
    """Sanitize message and block prompt-injection attempts."""
    cleaned = sanitize_untrusted_text(message, max_length=1500)
    if not cleaned:
        return "", "empty_message"
    if detect_prompt_injection(cleaned):
        return cleaned, "prompt_injection_detected"
    return cleaned, None


def validate_tool_execution(
    tool_name: str | None,
    raw_args: dict[str, Any],
    user_role: str,
    confirmed: bool,
) -> tuple[bool, str | None, bool, dict[str, Any]]:
    """
    Validate tool selection, role permissions, confirmation rules, and arguments.

    Returns: (allowed, error_message, confirmation_required, sanitized_args)
    """
    if not tool_name:
        return False, None, False, {}

    meta = TOOL_CATALOG.get(tool_name)
    if meta is None:
        return False, f"Unknown tool '{tool_name}' was rejected.", False, {}

    if user_role not in meta.allowed_roles:
        return False, f"Access denied: role '{user_role}' cannot use '{tool_name}'.", False, {}

    # Strip any untrusted auth_token/user_id that an LLM or prompt tried to inject
    sanitized_args = {
        k: v for k, v in (raw_args or {}).items() if k not in FORBIDDEN_UNTRUSTED_ARGS
    }

    if meta.permission_level == ToolPermissionLevel.WRITE_SENSITIVE or meta.requires_confirmation:
        if not confirmed:
            return False, None, True, sanitized_args
        sanitized_args["confirmed"] = True

    return True, None, False, sanitized_args
