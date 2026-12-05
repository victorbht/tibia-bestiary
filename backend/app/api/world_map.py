from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select
from app.database import get_session
from app.models import Character, HuntObjective, WeeklyHuntTarget
from app.services.world_map import map_catalog
router = APIRouter(prefix='/world-map', tags=['world-map'])

@router.get('')
def get_map_catalog():
    return map_catalog()


personal_router = APIRouter(prefix='/characters/{character_id}/world-map', tags=['world-map'])

@personal_router.get('')
def get_personal_map_targets(character_id: int, session: Session = Depends(get_session)):
    if session.get(Character, character_id) is None:
        raise HTTPException(404, 'Personagem não encontrado.')
    return {'character_id': character_id,
            'weekly_ids': list(session.exec(select(WeeklyHuntTarget.creature_id).where(WeeklyHuntTarget.character_id == character_id).order_by(WeeklyHuntTarget.creature_id)).all()),
            'objective_ids': list(session.exec(select(HuntObjective.creature_id).where(HuntObjective.character_id == character_id).order_by(HuntObjective.creature_id)).all())}
