import logging

from pydantic import BaseModel, Field

from app.services.llm import get_chat_model
from app.services.workflow.prompts import ANALYSIS_SYSTEM, ANALYSIS_USER
from app.services.workflow.state import ResearchState
from app.services.workflow.utils import format_research_context, now_iso

logger = logging.getLogger(__name__)


class ExtractedBriefing(BaseModel):
    company_overview: str = ""
    products_services: str = ""
    target_customers: str = ""
    business_signals: str = ""
    risks_challenges: str = ""
    discovery_questions: list[str] = Field(default_factory=list)
    outreach_strategy: str = ""


def _empty_briefing() -> dict:
    return {
        "company_overview": "",
        "products_services": "",
        "target_customers": "",
        "business_signals": "",
        "risks_challenges": "",
        "discovery_questions": [],
        "outreach_strategy": "",
    }


def analysis_node(state: ResearchState) -> dict:
    """Synthesize accumulated raw research into the structured briefing draft."""
    error: str | None = None
    try:
        llm = get_chat_model().with_structured_output(ExtractedBriefing)
        result: ExtractedBriefing = llm.invoke(
            [
                {"role": "system", "content": ANALYSIS_SYSTEM},
                {
                    "role": "user",
                    "content": ANALYSIS_USER.format(
                        company_name=state["company_name"],
                        website=state["website"],
                        objective=state["objective"],
                        research_context=format_research_context(state.get("raw_research", [])),
                    ),
                },
            ]
        )
        extracted = result.model_dump()
        status = "completed"
    except Exception as exc:
        logger.exception("analysis node failed")
        extracted = state.get("extracted") or _empty_briefing()
        status = "completed_with_errors"
        error = str(exc)

    log_entry = {
        "node": "analysis",
        "status": status,
        "timestamp": now_iso(),
        "summary": "Synthesized research into draft briefing sections",
    }

    update: dict = {"extracted": extracted, "logs": [log_entry]}
    if error:
        update["errors"] = [f"analysis: {error}"]
    return update
