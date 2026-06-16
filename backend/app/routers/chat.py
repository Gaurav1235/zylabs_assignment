import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session as DBSession

from app import models, schemas
from app.database import get_db
from app.services.chat_service import generate_chat_reply

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/{session_id}/chat", response_model=list[schemas.ChatMessageSchema])
def get_chat_history(session_id: str, db: DBSession = Depends(get_db)):
    session = db.get(models.ResearchSession, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")

    return (
        db.query(models.ChatMessage)
        .filter(models.ChatMessage.session_id == session_id)
        .order_by(models.ChatMessage.created_at)
        .all()
    )


@router.post("/{session_id}/chat", response_model=schemas.ChatMessageSchema, status_code=201)
def post_chat_message(session_id: str, payload: schemas.ChatMessageCreate, db: DBSession = Depends(get_db)):
    session = db.get(models.ResearchSession, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")

    report = (
        db.query(models.Report)
        .filter(models.Report.session_id == session_id)
        .order_by(models.Report.created_at.desc())
        .first()
    )
    if report is None:
        raise HTTPException(status_code=400, detail="The research report isn't ready yet - run the workflow first")

    message = payload.message.strip()
    if not message:
        raise HTTPException(status_code=422, detail="message must not be empty")

    history = (
        db.query(models.ChatMessage)
        .filter(models.ChatMessage.session_id == session_id)
        .order_by(models.ChatMessage.created_at)
        .all()
    )

    db.add(models.ChatMessage(session_id=session_id, role="user", content=message))
    db.commit()

    try:
        reply_text = generate_chat_reply(
            company_name=session.company_name,
            report=report.sections,
            history=[{"role": h.role, "content": h.content} for h in history],
            message=message,
        )
    except Exception as exc:
        logger.exception("chat generation failed for session %s", session_id)
        raise HTTPException(status_code=502, detail=f"Chat generation failed: {exc}") from exc

    assistant_message = models.ChatMessage(session_id=session_id, role="assistant", content=reply_text)
    db.add(assistant_message)
    db.commit()
    db.refresh(assistant_message)
    return assistant_message
