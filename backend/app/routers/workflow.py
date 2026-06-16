import asyncio
import json
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session as DBSession

from app import models, schemas
from app.database import SessionLocal, get_db
from app.services.workflow.graph import build_initial_state, get_compiled_graph

logger = logging.getLogger(__name__)

router = APIRouter()

# run_id -> list of subscriber queues, used to fan out live progress events
# to any SSE clients connected to that run. In-memory only: a production
# deployment with multiple workers would use a shared pub/sub (e.g. Redis).
_subscribers: dict[str, list[asyncio.Queue]] = {}


def _publish(run_id: str, event: dict) -> None:
    for queue in _subscribers.get(run_id, []):
        queue.put_nowait(event)


def _sse_format(event: dict) -> str:
    return f"data: {json.dumps(event)}\n\n"


@router.post("/{session_id}/runs", response_model=schemas.RunTriggerResponse, status_code=202)
async def start_run(session_id: str, db: DBSession = Depends(get_db)):
    session = db.get(models.ResearchSession, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")

    active = (
        db.query(models.WorkflowRun)
        .filter(models.WorkflowRun.session_id == session_id, models.WorkflowRun.status == "running")
        .first()
    )
    if active is not None:
        raise HTTPException(status_code=409, detail="A workflow run is already in progress for this session")

    run = models.WorkflowRun(session_id=session_id, status="running")
    db.add(run)
    session.status = "running"
    db.commit()
    db.refresh(run)

    initial_state = build_initial_state(session_id, session.company_name, session.website, session.objective)
    asyncio.create_task(_execute_workflow(run.id, session_id, initial_state))

    logger.info("started workflow run %s for session %s", run.id, session_id)
    return schemas.RunTriggerResponse(run=schemas.WorkflowRunSummary.model_validate(run))


@router.get("/{session_id}/runs/{run_id}/events")
async def stream_run_events(session_id: str, run_id: str, db: DBSession = Depends(get_db)):
    run = db.get(models.WorkflowRun, run_id)
    if run is None or run.session_id != session_id:
        raise HTTPException(status_code=404, detail="Run not found")

    queue: asyncio.Queue = asyncio.Queue()
    _subscribers.setdefault(run_id, []).append(queue)

    existing_steps = (
        db.query(models.WorkflowStep)
        .filter(models.WorkflowStep.run_id == run_id)
        .order_by(models.WorkflowStep.created_at)
        .all()
    )
    replay_events = [
        {
            "type": "step",
            "node": step.node_name,
            "status": step.status,
            "summary": step.summary,
            "timestamp": step.created_at.isoformat(),
        }
        for step in existing_steps
    ]

    terminal_event = None
    if run.status in ("completed", "failed"):
        terminal_event = {"type": "done", "status": run.status, "error": run.error}

    async def event_stream():
        try:
            for event in replay_events:
                yield _sse_format(event)
            if terminal_event:
                yield _sse_format(terminal_event)
                return
            while True:
                event = await queue.get()
                yield _sse_format(event)
                if event.get("type") == "done":
                    break
        finally:
            subscribers = _subscribers.get(run_id, [])
            if queue in subscribers:
                subscribers.remove(queue)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


async def _execute_workflow(run_id: str, session_id: str, initial_state: dict | None) -> None:
    """Run (or resume) the LangGraph workflow for a run, persisting progress
    as it goes and publishing SSE events to any connected subscribers.

    Passing ``initial_state=None`` resumes execution from the run's last
    checkpoint (used on server restart for runs that were left "running").
    """
    db = SessionLocal()
    try:
        run = db.get(models.WorkflowRun, run_id)
        session = db.get(models.ResearchSession, session_id)
        graph = await get_compiled_graph()
        config = {"configurable": {"thread_id": run_id}}

        async for event in graph.astream(initial_state, config=config, stream_mode="updates"):
            for node_name, update in event.items():
                for log_entry in update.get("logs") or []:
                    step = models.WorkflowStep(
                        run_id=run_id,
                        node_name=log_entry.get("node", node_name),
                        status=log_entry.get("status", "completed"),
                        summary=log_entry.get("summary"),
                        output_summary=log_entry.get("detail"),
                    )
                    db.add(step)
                    db.commit()
                    _publish(
                        run_id,
                        {
                            "type": "step",
                            "node": step.node_name,
                            "status": step.status,
                            "summary": step.summary,
                            "timestamp": step.created_at.isoformat(),
                        },
                    )

                run.current_node = node_name
                if "iteration" in update:
                    run.iteration = update["iteration"]
                db.commit()

        final_state = await graph.aget_state(config)
        report_sections = (final_state.values or {}).get("report") or {}

        db.add(models.Report(session_id=session_id, run_id=run_id, sections=report_sections))
        run.status = "completed"
        run.completed_at = datetime.now(timezone.utc)
        session.status = "completed"
        db.commit()

        _publish(run_id, {"type": "done", "status": "completed", "error": None})
        logger.info("workflow run %s completed", run_id)
    except Exception as exc:
        logger.exception("workflow run %s failed", run_id)
        db.rollback()
        run = db.get(models.WorkflowRun, run_id)
        session = db.get(models.ResearchSession, session_id)
        if run is not None:
            run.status = "failed"
            run.error = str(exc)
            run.completed_at = datetime.now(timezone.utc)
        if session is not None:
            session.status = "failed"
        db.commit()
        _publish(run_id, {"type": "done", "status": "failed", "error": str(exc)})
    finally:
        db.close()
        _subscribers.pop(run_id, None)


async def resume_interrupted_runs() -> None:
    """Called on startup: any run left in "running" status (e.g. the process
    was killed mid-workflow) is resumed from its last LangGraph checkpoint."""
    db = SessionLocal()
    try:
        stale_runs = db.query(models.WorkflowRun).filter(models.WorkflowRun.status == "running").all()
        run_ids = [run.id for run in stale_runs]
        session_ids = {run.id: run.session_id for run in stale_runs}
    finally:
        db.close()

    for run_id in run_ids:
        logger.info("resuming interrupted workflow run %s", run_id)
        asyncio.create_task(_execute_workflow(run_id, session_ids[run_id], None))
