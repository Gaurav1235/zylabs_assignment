import logging

from pydantic import BaseModel, Field

from app.services.llm import get_chat_model
from app.services.workflow.prompts import PLANNER_SYSTEM, PLANNER_USER
from app.services.workflow.state import ResearchState
from app.services.workflow.utils import now_iso

logger = logging.getLogger(__name__)


class ResearchPlan(BaseModel):
    queries: list[str] = Field(description="3-6 focused web search queries")


_DEFAULT_QUERY_TEMPLATES = [
    "{company} company overview",
    "{company} products and services",
    "{company} news funding announcement",
    "{company} competitors",
]


def planner_node(state: ResearchState) -> dict:
    """Generate the initial set of research queries.

    On LLM failure, falls back to templated default queries so the graph
    can always proceed - the workflow should never dead-end on a single
    LLM call.
    """
    error: str | None = None
    try:
        llm = get_chat_model().with_structured_output(ResearchPlan)
        plan: ResearchPlan = llm.invoke(
            [
                {"role": "system", "content": PLANNER_SYSTEM},
                {
                    "role": "user",
                    "content": PLANNER_USER.format(
                        company_name=state["company_name"],
                        website=state["website"],
                        objective=state["objective"],
                    ),
                },
            ]
        )
        queries = [q.strip() for q in plan.queries if q.strip()]
        if not queries:
            raise ValueError("planner returned no queries")
        status = "completed"
    except Exception as exc:
        logger.exception("planner node failed, using fallback queries")
        queries = [t.format(company=state["company_name"]) for t in _DEFAULT_QUERY_TEMPLATES]
        status = "completed_with_fallback"
        error = str(exc)

    log_entry = {
        "node": "planner",
        "status": status,
        "timestamp": now_iso(),
        "summary": f"Planned {len(queries)} research queries",
        "detail": {"queries": queries},
    }

    update: dict = {
        "research_plan": queries,
        "iteration": 0,
        "max_iterations": state.get("max_iterations", 2),
        "logs": [log_entry],
    }
    if error:
        update["errors"] = [f"planner: {error}"]
    return update
