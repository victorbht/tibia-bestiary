from datetime import date, datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, StrictInt
from sqlmodel import Session

from app.database import begin_character_write, get_session
from app.models import Character, CharacterGoal
from app.services.evolution import build_evolution, goal_payload

router = APIRouter(prefix="/characters/{character_id}", tags=["evolution"])


class GoalUpdate(BaseModel):
    daily_valid_kills: StrictInt | None = Field(default=None, ge=0, le=1_000_000_000)
    weekly_valid_kills: StrictInt | None = Field(default=None, ge=0, le=1_000_000_000)


@router.get("/goals")
def get_goals(character_id: int, session: Session = Depends(get_session)):
    if session.get(Character, character_id) is None:
        raise HTTPException(404, "Personagem não encontrado.")
    return goal_payload(session, character_id)


@router.patch("/goals")
def set_goals(character_id: int, payload: GoalUpdate, session: Session = Depends(get_session)):
    begin_character_write(session)
    if session.get(Character, character_id) is None:
        raise HTTPException(404, "Personagem não encontrado.")
    row = session.get(CharacterGoal, character_id) or CharacterGoal(character_id=character_id)
    if payload.daily_valid_kills is not None and payload.daily_valid_kills != row.daily_valid_kills:
        from app.services.streaks import set_streak_goal
        set_streak_goal(session, character_id, payload.daily_valid_kills)
    for key, value in payload.model_dump(exclude_none=True).items():
        setattr(row, key, value)
    row.updated_at = datetime.now(timezone.utc)
    session.add(row)
    session.commit()
    return goal_payload(session, character_id)


@router.get("/evolution")
def get_evolution(character_id: int, days: Literal["7", "28"] = "7", tz: str = "America/Sao_Paulo",
                  end: date | None = None, session: Session = Depends(get_session)):
    if session.get(Character, character_id) is None:
        raise HTTPException(404, "Personagem não encontrado.")
    return build_evolution(session, character_id, int(days), tz, end)


@router.get("/streak")
def get_streak(character_id: int, session: Session = Depends(get_session)):
    if session.get(Character, character_id) is None:
        raise HTTPException(404, "Personagem não encontrado.")
    from app.services.streaks import streak_payload
    return streak_payload(session, character_id)


@router.get('/hunt-performance/weekly')
def weekly_hunt_performance(character_id:int,tz:str='America/Sao_Paulo',end:date|None=None,session:Session=Depends(get_session)):
    if session.get(Character,character_id)is None:raise HTTPException(404,'Personagem não encontrado.')
    from app.services.weekly_performance import build_weekly_performance
    return build_weekly_performance(session,character_id,tz,end)
