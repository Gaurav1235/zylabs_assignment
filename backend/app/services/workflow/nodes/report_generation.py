from app.services.workflow.state import ResearchState
from app.services.workflow.utils import dedupe_sources, now_iso


def report_generation_node(state: ResearchState) -> dict:
    """Assemble the final structured report from accumulated state.

    This is a deterministic assembly step (no LLM call) - the analysis node
    already produced the section content, and quality_check already produced
    the list of unresolved issues. This keeps the final step cheap, fast, and
    guaranteed to produce a well-formed report even if earlier nodes degraded.
    """
    extracted = state.get("extracted") or {}
    sources = dedupe_sources(state.get("sources", []))
    unknowns = state.get("quality_issues") or []

    report = {
        "company_overview": extracted.get("company_overview", ""),
        "products_services": extracted.get("products_services", ""),
        "target_customers": extracted.get("target_customers", ""),
        "business_signals": extracted.get("business_signals", ""),
        "risks_challenges": extracted.get("risks_challenges", ""),
        "discovery_questions": extracted.get("discovery_questions", []),
        "outreach_strategy": extracted.get("outreach_strategy", ""),
        "unknowns": unknowns,
        "sources": sources,
    }

    log_entry = {
        "node": "report_generation",
        "status": "completed",
        "timestamp": now_iso(),
        "summary": f"Report generated with {len(sources)} source(s) and {len(unknowns)} open question(s)",
    }

    return {"report": report, "logs": [log_entry]}
