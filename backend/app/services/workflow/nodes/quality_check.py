import json
import logging

from pydantic import BaseModel, Field

from app.services.llm import get_chat_model
from app.services.workflow.prompts import QUALITY_CHECK_SYSTEM, QUALITY_CHECK_USER
from app.services.workflow.state import ResearchState
from app.services.workflow.utils import now_iso

logger = logging.getLogger(__name__)


class QualityAssessment(BaseModel):
    quality_passed: bool
    issues: list[str] = Field(default_factory=list)
    additional_queries: list[str] = Field(default_factory=list)


def quality_check_node(state: ResearchState) -> dict:
    """Review the draft briefing and decide whether another research pass is
    needed. This is the node that drives the conditional retry loop.

    On LLM failure, "fails open" (treats the draft as good enough) so a
    transient error here can never cause an infinite loop.
    """
    iteration = state.get("iteration", 0)
    max_iterations = state.get("max_iterations", 2)
    error: str | None = None

    try:
        llm = get_chat_model().with_structured_output(QualityAssessment)
        result: QualityAssessment = llm.invoke(
            [
                {"role": "system", "content": QUALITY_CHECK_SYSTEM},
                {
                    "role": "user",
                    "content": QUALITY_CHECK_USER.format(
                        objective=state["objective"],
                        draft_json=json.dumps(state.get("extracted", {}), indent=2),
                        source_count=len(state.get("raw_research", [])),
                    ),
                },
            ]
        )
        quality_passed = result.quality_passed
        issues = result.issues
        additional_queries = [q.strip() for q in result.additional_queries if q.strip()]
        status = "completed"
    except Exception as exc:
        logger.exception("quality_check node failed, treating draft as acceptable")
        quality_passed = True
        issues = []
        additional_queries = []
        status = "completed_with_fallback"
        error = str(exc)

    will_retry = not quality_passed and additional_queries and iteration < max_iterations

    update: dict = {
        "quality_passed": quality_passed,
        "quality_issues": issues,
    }
    if will_retry:
        update["research_plan"] = additional_queries
        update["iteration"] = iteration + 1
        summary = f"Found {len(issues)} issue(s); queued {len(additional_queries)} follow-up query(ies)"
    else:
        update["research_plan"] = []
        summary = "Briefing passed quality check" if quality_passed else "Quality issues remain but iteration budget reached"

    update["logs"] = [
        {
            "node": "quality_check",
            "status": status,
            "timestamp": now_iso(),
            "summary": summary,
            "detail": {"issues": issues, "iteration": iteration},
        }
    ]
    if error:
        update["errors"] = [f"quality_check: {error}"]
    return update


def route_after_quality_check(state: ResearchState) -> str:
    if not state.get("quality_passed", True) and state.get("research_plan"):
        return "research"
    return "report_generation"
