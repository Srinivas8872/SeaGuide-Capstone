import re


def clean_text(text: str) -> str:
    """Normalize whitespace and strip control characters."""
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text or "")
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 100) -> list[str]:
    """Split text into overlapping character chunks respecting word/sentence boundaries."""
    cleaned = clean_text(text)
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size:
        return [cleaned]

    chunks: list[str] = []
    start = 0
    step_back = min(overlap, max(0, chunk_size // 2))

    while start < len(cleaned):
        end = min(len(cleaned), start + chunk_size)
        if end < len(cleaned):
            split_pos = max(
                cleaned.rfind(". ", start, end),
                cleaned.rfind("\n", start, end),
                cleaned.rfind(" ", start, end),
            )
            if split_pos > start + (chunk_size // 3):
                end = split_pos + 1

        chunk = cleaned[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(cleaned):
            break
        start = max(start + 1, end - step_back)

    return chunks


_HEADING_RE = re.compile(r"^#{1,4}\s+(.+?)\s*$", re.MULTILINE)
_PAGE_RE = re.compile(r"^\[Page\s+(\d+)\]\s*$", re.MULTILINE)


def chunk_text_with_metadata(
    text: str,
    chunk_size: int = 500,
    overlap: int = 100,
) -> list[dict[str, object]]:
    """Split text into chunks while preserving the nearest Markdown section heading and page marker."""
    cleaned = clean_text(text)
    if not cleaned:
        return []

    headings = [(m.start(), m.group(1).strip()) for m in _HEADING_RE.finditer(cleaned)]
    pages = [(m.start(), int(m.group(1))) for m in _PAGE_RE.finditer(cleaned)]
    raw_chunks = chunk_text(cleaned, chunk_size=chunk_size, overlap=overlap)

    result: list[dict[str, object]] = []
    search_cursor = 0
    for idx, chunk in enumerate(raw_chunks):
        pos = cleaned.find(chunk, search_cursor)
        if pos == -1:
            pos = cleaned.find(chunk)
        if pos != -1:
            search_cursor = max(search_cursor, pos)

        section: str | None = None
        if pos != -1 and headings:
            for h_pos, h_title in headings:
                if h_pos <= pos:
                    section = h_title
                else:
                    break
            # Also check if a heading starts inside this chunk when none preceded it
            if section is None:
                m_inside = _HEADING_RE.search(chunk)
                if m_inside:
                    section = m_inside.group(1).strip()

        page_number: int | None = None
        if pos != -1 and pages:
            for p_pos, p_num in pages:
                if p_pos <= pos:
                    page_number = p_num
                else:
                    break
            if page_number is None:
                m_page_inside = _PAGE_RE.search(chunk)
                if m_page_inside:
                    page_number = int(m_page_inside.group(1))

        result.append(
            {
                "text": chunk,
                "section": section,
                "page_number": page_number,
                "chunk_index": idx,
                "reference": f"Chunk {idx + 1}",
            }
        )
    return result
