from __future__ import annotations

try:
    from duckduckgo_search import DDGS
    _DDGS_AVAILABLE = True
except ImportError:
    _DDGS_AVAILABLE = False


def web_search(query: str, max_results: int = 5) -> list[dict]:
    if not _DDGS_AVAILABLE:
        return [{"error": "duckduckgo-search is not installed. Run: pip install duckduckgo-search"}]
    try:
        with DDGS() as ddgs:
            raw = list(ddgs.text(query, max_results=max_results))
        return [
            {
                "title": r.get("title", ""),
                "url": r.get("href", ""),
                "snippet": r.get("body", ""),
            }
            for r in raw
        ]
    except Exception as exc:
        return [{"error": str(exc)}]
