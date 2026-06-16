"""Assembles the research LangGraph workflow.

Graph shape:

    planner -> research -> analysis -> quality_check --(issues & budget left)--> research
                                                       \\--(else)--> report_generation -> END

A SQLite-backed checkpointer is attached so an in-progress run can be
resumed (from its last completed node) if the server restarts mid-run -
see ``app.routers.workflow`` for the resume-on-startup logic.
"""

import asyncio
import os

import aiosqlite
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.graph import END, START, StateGraph

from app.config import settings
from app.services.workflow.nodes.analysis import analysis_node
from app.services.workflow.nodes.planner import planner_node
from app.services.workflow.nodes.quality_check import quality_check_node, route_after_quality_check
from app.services.workflow.nodes.report_generation import report_generation_node
from app.services.workflow.nodes.research import research_node
from app.services.workflow.state import ResearchState


def _build_graph(checkpointer) -> "CompiledStateGraph":
    graph = StateGraph(ResearchState)

    graph.add_node("planner", planner_node)
    graph.add_node("research", research_node)
    graph.add_node("analysis", analysis_node)
    graph.add_node("quality_check", quality_check_node)
    graph.add_node("report_generation", report_generation_node)

    graph.add_edge(START, "planner")
    graph.add_edge("planner", "research")
    graph.add_edge("research", "analysis")
    graph.add_edge("analysis", "quality_check")
    graph.add_conditional_edges(
        "quality_check",
        route_after_quality_check,
        {"research": "research", "report_generation": "report_generation"},
    )
    graph.add_edge("report_generation", END)

    return graph.compile(checkpointer=checkpointer)


_compiled_graph = None
_checkpointer = None
_lock = asyncio.Lock()


async def get_compiled_graph():
    """Return a process-wide compiled graph, lazily initialized with an
    async SQLite checkpointer."""
    global _compiled_graph, _checkpointer

    if _compiled_graph is not None:
        return _compiled_graph

    async with _lock:
        if _compiled_graph is not None:
            return _compiled_graph

        checkpoint_dir = os.path.dirname(settings.checkpoint_db_path)
        if checkpoint_dir:
            os.makedirs(checkpoint_dir, exist_ok=True)

        conn = await aiosqlite.connect(settings.checkpoint_db_path)
        _checkpointer = AsyncSqliteSaver(conn)
        _compiled_graph = _build_graph(_checkpointer)
        return _compiled_graph


def build_initial_state(session_id: str, company_name: str, website: str, objective: str) -> ResearchState:
    return ResearchState(
        session_id=session_id,
        company_name=company_name,
        website=website,
        objective=objective,
        research_plan=[],
        raw_research=[],
        sources=[],
        extracted={},
        quality_passed=False,
        quality_issues=[],
        iteration=0,
        max_iterations=settings.max_iterations,
        report={},
        logs=[],
        errors=[],
    )
