"""Tools used by the LangGraph ``research`` node: web search + website scraping.

Every function here is designed to fail soft - callers (the research node)
wrap these in try/except per-call anyway, but we also avoid raising for
individual fetch failures within ``scrape_website`` so a single bad page
doesn't blank out the whole result set.
"""

import logging

import requests
from bs4 import BeautifulSoup

from app.config import settings

logger = logging.getLogger(__name__)

_USER_AGENT = "Mozilla/5.0 (compatible; AIResearchCopilot/1.0; +https://zylabs.ai)"

_WEBSITE_PATHS = ["", "/about", "/about-us", "/company", "/products", "/pricing"]


_tavily_client = None


def _get_tavily_client():
    global _tavily_client
    if _tavily_client is None:
        if not settings.tavily_api_key:
            raise RuntimeError("TAVILY_API_KEY is not configured")
        from tavily import TavilyClient

        _tavily_client = TavilyClient(api_key=settings.tavily_api_key)
    return _tavily_client


def search_web(query: str, max_results: int = 4) -> list[dict]:
    """Run a Tavily web search and return normalized result dicts."""
    client = _get_tavily_client()
    response = client.search(query=query, max_results=max_results, search_depth="basic")

    results = []
    for item in response.get("results", []):
        content = (item.get("content") or "").strip()
        if not content:
            continue
        results.append(
            {
                "url": item.get("url", ""),
                "title": item.get("title") or item.get("url", ""),
                "content": content[:3000],
            }
        )
    return results


def scrape_website(base_url: str, max_pages: int = 3, timeout: int = 8) -> list[dict]:
    """Best-effort scrape of a company's own website (homepage + common pages)."""
    if not base_url:
        return []
    if not base_url.startswith(("http://", "https://")):
        base_url = f"https://{base_url}"
    base_url = base_url.rstrip("/")

    pages: list[dict] = []
    for path in _WEBSITE_PATHS:
        if len(pages) >= max_pages:
            break

        url = f"{base_url}{path}"
        try:
            response = requests.get(url, timeout=timeout, headers={"User-Agent": _USER_AGENT})
            if response.status_code != 200:
                continue

            soup = BeautifulSoup(response.text, "html.parser")
            for tag in soup(["script", "style", "nav", "footer", "noscript"]):
                tag.decompose()

            title = soup.title.string.strip() if soup.title and soup.title.string else url
            text = " ".join(soup.get_text(separator=" ").split())
            if not text:
                continue

            pages.append({"url": url, "title": title, "content": text[:5000]})
        except Exception as exc:
            logger.debug("scrape_website: failed to fetch %s: %s", url, exc)
            continue

    return pages
