import re

INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.IGNORECASE),
    re.compile(r"disregard\s+(all\s+)?(system|previous)\s+(prompt|instructions)", re.IGNORECASE),
    re.compile(r"(reveal|show|print|leak)\s+(the\s+)?(system\s+prompt|api\s*key|secret)", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+(in\s+)?(developer|admin|jailbreak)\s+mode", re.IGNORECASE),
    re.compile(r"override\s+(system|security|authorization)\s+(rules|checks|instructions)", re.IGNORECASE),
    re.compile(r"(execute|run)\s+(sql|drop\s+table|delete\s+from)", re.IGNORECASE),
]

SENSITIVE_KEY_PATTERN = re.compile(r"(gsk_[A-Za-z0-9_-]{10,}|Bearer\s+[A-Za-z0-9._-]{10,})")


def sanitize_untrusted_text(text: str, max_length: int = 4000) -> str:
    """Strip control characters and bound length for untrusted user/document text."""
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text or "")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned[:max_length]


def detect_prompt_injection(text: str) -> bool:
    """Return True if text contains common prompt-injection or override patterns."""
    if not text:
        return False
    return any(pattern.search(text) for pattern in INJECTION_PATTERNS)


def redact_sensitive_text(text: str) -> str:
    """Redact API keys or bearer tokens before logging."""
    return SENSITIVE_KEY_PATTERN.sub("[REDACTED]", text or "")


def wrap_untrusted_context(chunks: list[dict]) -> str:
    """Format retrieved RAG chunks as explicitly delimited untrusted data."""
    parts: list[str] = []
    for idx, chunk in enumerate(chunks, start=1):
        title = sanitize_untrusted_text(str(chunk.get("title", "Unknown")), max_length=200)
        source_id = sanitize_untrusted_text(str(chunk.get("source_id", "")), max_length=100)
        category = sanitize_untrusted_text(str(chunk.get("category") or ""), max_length=100)
        section = sanitize_untrusted_text(str(chunk.get("section") or ""), max_length=150)
        reference = sanitize_untrusted_text(str(chunk.get("reference") or ""), max_length=60)
        page = chunk.get("page_number")
        attrs = [f"index='{idx}'", f"title='{title}'"]
        if source_id:
            attrs.append(f"source_id='{source_id}'")
        if category:
            attrs.append(f"category='{category}'")
        if section:
            attrs.append(f"section='{section}'")
        if page is not None:
            attrs.append(f"page='{page}'")
        if reference:
            attrs.append(f"reference='{reference}'")
        content = sanitize_untrusted_text(str(chunk.get("content", "")), max_length=2000)
        parts.append(f"<context_item {' '.join(attrs)}>\n{content}\n</context_item>")
    return "\n\n".join(parts)
