import logging

from app.services.research_tools import scrape_website, search_web
from app.services.workflow.state import ResearchState
from app.services.workflow.utils import now_iso

logger = logging.getLogger(__name__)


def research_node(state: ResearchState) -> dict:
    """Gather raw research material: scrape the company's own site (first pass
    only) and run a Tavily search for each query currently in ``research_plan``.

    Every fetch is individually try/except'd - a failing source is recorded in
    ``errors`` and skipped, it never fails the whole node.
    """
    raw_research: list[dict] = []
    sources: list[dict] = []
    errors: list[str] = []

    if state.get("iteration", 0) == 0:
        try:
            pages = scrape_website(state["website"])
            for page in pages:
                raw_research.append(
                    {
                        "source_type": "website",
                        "url": page["url"],
                        "title": page["title"],
                        "content": page["content"],
                    }
                )
                sources.append({"url": page["url"], "title": page["title"], "type": "website"})
        except Exception as exc:
            logger.warning("research node: website scrape failed: %s", exc)
            errors.append(f"research: website scrape failed: {exc}")

    for query in state.get("research_plan", []):
        try:
            results = search_web(query)
            for r in results:
                raw_research.append(
                    {
                        "source_type": "search",
                        "query": query,
                        "url": r["url"],
                        "title": r["title"],
                        "content": r["content"],
                    }
                )
                sources.append({"url": r["url"], "title": r["title"], "type": "search"})
        except Exception as exc:
            logger.warning("research node: search failed for %r: %s", query, exc)
            errors.append(f"research: search failed for '{query}': {exc}")

    log_entry = {
        "node": "research",
        "status": "completed" if not errors else "completed_with_errors",
        "timestamp": now_iso(),
        "summary": f"Gathered {len(raw_research)} sources" + (f", {len(errors)} fetch errors" if errors else ""),
        "detail": {"queries": state.get("research_plan", []), "source_count": len(raw_research)},
    }

    update: dict = {"raw_research": raw_research, "sources": sources, "logs": [log_entry]}
    if errors:
        update["errors"] = errors
    return update
