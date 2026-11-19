from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app.database import get_session
from app.models import Character, Creature
from app.services.hunt_planner import suggest_hunt_spots

router = APIRouter(prefix="/characters/{character_id}/hunt-planner", tags=["hunt-planner"])


@router.get("/{creature_id}")
def get_hunt_suggestions(character_id: int, creature_id: int, session: Session = Depends(get_session)):
    if session.get(Character, character_id) is None:
        raise HTTPException(status_code=404, detail="Character not found")
    if session.get(Creature, creature_id) is None:
        raise HTTPException(status_code=404, detail="Creature not found")

    return suggest_hunt_spots(session, character_id, creature_id)
