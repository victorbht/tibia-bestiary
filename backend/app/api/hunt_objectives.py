from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app.database import begin_character_write, get_session
from app.models import Character, Creature, HuntObjective
from app.services.hunt_objectives import build_objectives, objective_ids

router = APIRouter(prefix="/characters/{character_id}/hunt-objectives", tags=["hunt-objectives"])


def require_character(session, character_id):
    if session.get(Character, character_id) is None:
        raise HTTPException(404, "Personagem não encontrado.")


@router.get("/ids")
def get_ids(character_id: int, session: Session = Depends(get_session)):
    require_character(session, character_id)
    return {"creature_ids": objective_ids(session, character_id)}


@router.get("")
def get_objectives(character_id: int, session: Session = Depends(get_session)):
    require_character(session, character_id)
    return build_objectives(session, character_id)


@router.put("/{creature_id}")
def save_objective(character_id: int, creature_id: int, session: Session = Depends(get_session)):
    begin_character_write(session)
    require_character(session, character_id)
    if session.get(Creature, creature_id) is None:
        raise HTTPException(404, "Criatura não encontrada.")
    if session.get(HuntObjective, (character_id, creature_id)) is None:
        session.add(HuntObjective(character_id=character_id, creature_id=creature_id))
    session.commit()
    return {"creature_id": creature_id, "saved": True}


@router.delete("/{creature_id}")
def remove_objective(character_id: int, creature_id: int, session: Session = Depends(get_session)):
    begin_character_write(session)
    require_character(session, character_id)
    row = session.get(HuntObjective, (character_id, creature_id))
    if row is not None:
        session.delete(row)
    session.commit()
    return {"creature_id": creature_id, "saved": False}
