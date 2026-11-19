from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app.database import get_session
from app.schemas.common import PawFurProgressUpdate
from app.services.paw_fur_service import get_paw_fur_overview, update_paw_fur_progress

router = APIRouter(prefix="/characters/{character_id}/paw-and-fur", tags=["paw-and-fur"])


@router.get("")
def get_paw_fur(character_id: int, session: Session = Depends(get_session)):
    result = get_paw_fur_overview(session, character_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Character not found")
    return result


@router.patch("/tasks/{task_slug}")
def update_task(
    character_id: int,
    task_slug: str,
    payload: PawFurProgressUpdate,
    session: Session = Depends(get_session),
):
    result = update_paw_fur_progress(
        session,
        character_id,
        task_slug,
        kills=payload.kills,
        completed_runs=payload.completed_runs,
        boss_killed=payload.boss_killed,
        active=payload.active,
    )
    if result is None:
        raise HTTPException(status_code=404, detail="Character not found")
    if result.get("error") == "task_not_found":
        raise HTTPException(status_code=404, detail="Paw and Fur task not found")
    return result
