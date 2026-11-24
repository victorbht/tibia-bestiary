import json
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlmodel import Session, select

from app.database import get_session
from app.models import Character, ProgressChange
from app.services.progress_history import capture_state, event_payload, undo_change

router = APIRouter(prefix="/characters/{character_id}/changes", tags=["progress-history"])


@router.get("")
def list_changes(character_id: int, limit: int = Query(20, ge=1, le=100),
                 offset: int = Query(0, ge=0), session: Session = Depends(get_session)):
    if session.get(Character, character_id) is None:
        raise HTTPException(404, "Personagem não encontrado.")
    total = session.exec(select(func.count()).select_from(ProgressChange).where(ProgressChange.character_id == character_id)).one()
    rows = session.exec(select(ProgressChange).where(ProgressChange.character_id == character_id)
        .order_by(ProgressChange.id.desc()).offset(offset).limit(limit)).all()
    hunt_ids = [change["key"] for row in rows for change in json.loads(row.changes_json) if change["kind"] == "hunt"]
    current = capture_state(session, character_id, hunt_ids=hunt_ids) if rows else {}
    later = session.exec(select(ProgressChange).where(ProgressChange.character_id == character_id,
        ProgressChange.id >= min(row.id for row in rows), ProgressChange.undone_at == None,
        ProgressChange.undo_of == None).order_by(ProgressChange.id.desc())).all() if rows else []
    return {"items": [event_payload(session, row, current=current, later_events=later) for row in rows], "total": total}


@router.get("/{event_id}")
def get_change(character_id: int, event_id: int, session: Session = Depends(get_session)):
    event = session.get(ProgressChange, event_id)
    if event is None or event.character_id != character_id:
        raise HTTPException(404, "Alteração não encontrada.")
    return event_payload(session, event, details=True)


@router.post("/{event_id}/undo")
def undo(character_id: int, event_id: int, session: Session = Depends(get_session)):
    return undo_change(session, character_id, event_id)
