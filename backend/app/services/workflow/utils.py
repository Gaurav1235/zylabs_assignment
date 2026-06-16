from datetime import datetime, timezone


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def format_research_context(raw_research: list[dict], max_chars: int = 12000) -> str:
    """Render accumulated research artifacts into a single text blob for LLM prompts,
    truncated to keep the prompt within a reasonable size."""
    if not raw_research:
        return "(no research material was gathered)"

    parts = []
    total = 0
    for item in raw_research:
        block = f"### {item.get('title', 'Untitled')} ({item.get('url', 'no url')})\n{item.get('content', '')}\n"
        if total + len(block) > max_chars:
            remaining = max_chars - total
            if remaining > 200:
                parts.append(block[:remaining] + "...[truncated]")
            break
        parts.append(block)
        total += len(block)

    return "\n".join(parts)


def dedupe_sources(sources: list[dict]) -> list[dict]:
    seen = set()
    deduped = []
    for source in sources:
        url = source.get("url")
        if not url or url in seen:
            continue
        seen.add(url)
        deduped.append(source)
    return deduped
