"""Shared state for the research LangGraph workflow.

Every node receives the full state and returns a partial update (a dict of
only the keys it changes). Fields annotated with ``operator.add`` are
accumulated across node invocations (important for ``raw_research`` and
``sources``, which grow across research/quality-check retry loops, and for
``logs``/``errors`` which form an append-only audit trail used to drive the
workflow progress UI).
"""

import operator
from typing import Annotated, TypedDict


class ResearchState(TypedDict, total=False):
    # Inputs
    session_id: str
    company_name: str
    website: str
    objective: str

    # Planner output - queries/topics to research. Replaced (not accumulated)
    # each time the planner/quality-check produces a new batch.
    research_plan: list[str]

    # Research output - accumulates across iterations
    raw_research: Annotated[list[dict], operator.add]
    sources: Annotated[list[dict], operator.add]

    # Analysis output - structured draft of the report sections
    extracted: dict

    # Quality check output
    quality_passed: bool
    quality_issues: list[str]
    iteration: int
    max_iterations: int

    # Final output
    report: dict

    # Audit trail
    logs: Annotated[list[dict], operator.add]
    errors: Annotated[list[str], operator.add]
