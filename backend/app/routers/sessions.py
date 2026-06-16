import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session as DBSession

from app import models, schemas
from app.database import get_db

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("", response_model=schemas.SessionSummary, status_code=201)
def create_session(payload: schemas.SessionCreate, db: DBSession = Depends(get_db)):
    session = models.ResearchSession(
        company_name=payload.company_name.strip(),
        website=payload.website.strip(),
        objective=payload.objective.strip(),
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    logger.info("created session %s for %s", session.id, session.company_name)
    return session


@router.get("", response_model=list[schemas.SessionSummary])
def list_sessions(db: DBSession = Depends(get_db)):
    return db.query(models.ResearchSession).order_by(models.ResearchSession.created_at.desc()).all()


@router.get("/{session_id}", response_model=schemas.SessionDetail)
def get_session(session_id: str, db: DBSession = Depends(get_db)):
    session = db.get(models.ResearchSession, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")

    latest_run = (
        db.query(models.WorkflowRun)
        .filter(models.WorkflowRun.session_id == session_id)
        .order_by(models.WorkflowRun.started_at.desc())
        .first()
    )
    report = (
        db.query(models.Report)
        .filter(models.Report.session_id == session_id)
        .order_by(models.Report.created_at.desc())
        .first()
    )

    return schemas.SessionDetail(
        **schemas.SessionSummary.model_validate(session).model_dump(),
        latest_run=schemas.WorkflowRunSummary.model_validate(latest_run) if latest_run else None,
        report=report.sections if report else None,
    )
