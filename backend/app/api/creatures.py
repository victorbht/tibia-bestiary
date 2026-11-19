from fastapi import APIRouter, Depends, Query
from sqlmodel import Session, col, select

from app.database import get_session
from app.models import Creature

router = APIRouter(prefix="/creatures", tags=["creatures"])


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
