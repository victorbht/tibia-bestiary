from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import delete
from sqlmodel import Session, select

from app.database import get_session, begin_character_write
from app.models import Character, Creature, WeeklyHuntTarget
from app.services.hunt_planner import suggest_hunt_spots
from app.services.weekly_hunts import weekly_hunt_plan

router = APIRouter(prefix="/characters/{character_id}/hunt-planner", tags=["hunt-planner"])


class WeeklySelection(BaseModel):
    creature_ids: list[int] = Field(max_length=30)


@router.get("/weekly")
def get_weekly_plan(character_id: int, within_level: bool = False, vocation_only: bool = False,
                    session: Session = Depends(get_session)):
    character = session.get(Character, character_id)
    if character is None:
        raise HTTPException(404, "Personagem não encontrado.")
    return weekly_hunt_plan(session, character, within_level=within_level, vocation_only=vocation_only)


@router.put("/weekly/targets")
def save_weekly_targets(character_id: int, payload: WeeklySelection, session: Session = Depends(get_session)):
    begin_character_write(session)
    if session.get(Character, character_id) is None:
        raise HTTPException(404, "Personagem não encontrado.")
    ids = set(payload.creature_ids)
    found = set(session.exec(select(Creature.id).where(Creature.id.in_(ids))).all()) if ids else set()
    if ids != found:
        raise HTTPException(422, "Uma das criaturas selecionadas não existe no catálogo.")
    session.execute(delete(WeeklyHuntTarget).where(WeeklyHuntTarget.character_id == character_id))
    for creature_id in sorted(ids):
        session.add(WeeklyHuntTarget(character_id=character_id, creature_id=creature_id))
    session.commit()
    return {"creature_ids": sorted(ids)}


@router.get("/recommendations")
def get_recommendations(character_id: int, within_level: bool = False, vocation_only: bool = False,
                        include_seasonal: bool = False, goal: Literal["bestiary", "xp", "profit"] = "bestiary",
                        history_filter: Literal["all", "tested", "untested"] = "all", session: Session = Depends(get_session)):
    from app.services.personalized_hunts import personalized_hunt_plan
    character = session.get(Character, character_id)
    if character is None:
        raise HTTPException(404, "Personagem não encontrado.")
    return personalized_hunt_plan(session, character, within_level=within_level,
                                  vocation_only=vocation_only, include_seasonal=include_seasonal, goal=goal, history_filter=history_filter)


@router.get("/next-action")
def get_dashboard_next_action(character_id: int, session: Session = Depends(get_session)):
    character = session.get(Character, character_id)
    if character is None:
        raise HTTPException(404, "Personagem não encontrado.")
    from app.services.dashboard_next_action import dashboard_next_action
    return dashboard_next_action(session, character)


@router.get("/{creature_id}")
def get_hunt_suggestions(character_id: int, creature_id: int, session: Session = Depends(get_session)):
    if session.get(Character, character_id) is None:
        raise HTTPException(status_code=404, detail="Character not found")
    if session.get(Creature, creature_id) is None:
        raise HTTPException(status_code=404, detail="Creature not found")

    return suggest_hunt_spots(session, character_id, creature_id)
