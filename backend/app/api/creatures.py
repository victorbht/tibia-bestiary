from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, col, select

from app.database import get_session
from app.models import Creature
from app.services.hunt_planner import suggest_hunt_spots

router = APIRouter(prefix="/creatures", tags=["creatures"])


@router.get("/{creature_id}/hunt-planner")
def creature_hunt_suggestions(creature_id: int, session: Session = Depends(get_session)):
    result = suggest_hunt_spots(session, None, creature_id)
    if result is None:
        raise HTTPException(404, "Criatura não encontrada.")
    return result


@router.get("", response_model=list[Creature])
def list_creatures(
    q: str | None = Query(default=None),
    bestiary_class: str | None = None,
    difficulty: str | None = None,
    session: Session = Depends(get_session),
):
    statement = select(Creature)
    if q:
        statement = statement.where(col(Creature.name).ilike(f"%{q.strip()}%"))
    if bestiary_class:
        statement = statement.where(Creature.bestiary_class == bestiary_class)
    if difficulty:
        statement = statement.where(Creature.difficulty == difficulty)
    return session.exec(statement.order_by(Creature.name)).all()


@router.get("/{creature_id}/combat")
def creature_combat(creature_id: int, session: Session = Depends(get_session)):
    from app.services.boss_details import get_creature_combat
    creature = session.get(Creature, creature_id)
    if creature is None:
        raise HTTPException(404, "Criatura não encontrada.")
    try:
        return get_creature_combat(creature.name)
    except (OSError, ValueError, TypeError):
        raise HTTPException(502, "Dados de combate indisponíveis no momento. Tente novamente.")
