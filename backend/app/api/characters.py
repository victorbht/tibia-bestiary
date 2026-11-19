from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, text
from sqlmodel import Session, select

from app.database import get_session
from app.models import BestiaryProgress, BestiaryUpdate, BosstiaryProgress, Character, HuntImport, PawFurProgress
from app.schemas.common import CharacterCreate, CharacterUpdate

router = APIRouter(prefix="/characters", tags=["characters"])


def _validate_name(session: Session, name: str, character_id: int | None = None) -> str:
    name = " ".join(name.split())
    if not name:
        raise HTTPException(422, "Informe o nome do personagem.")
    if any(row.id != character_id and " ".join(row.name.split()).casefold() == name.casefold()
           for row in session.exec(select(Character))):
        raise HTTPException(409, "Já existe um personagem com esse nome.")
    return name


@router.post("", response_model=Character)
def create_character(payload: CharacterCreate, session: Session = Depends(get_session)):
    session.execute(text("BEGIN IMMEDIATE"))
    character = Character(
        name=_validate_name(session, payload.name),
        world=payload.world.strip() if payload.world else None,
        level=payload.level,
        vocation=payload.vocation.strip() if payload.vocation else None,
    )
    session.add(character)
    session.commit()
    session.refresh(character)
    return character


@router.get("", response_model=list[Character])
def list_characters(session: Session = Depends(get_session)):
    return session.exec(select(Character).order_by(Character.name)).all()


@router.get("/{character_id}", response_model=Character)
def get_character(character_id: int, session: Session = Depends(get_session)):
    character = session.get(Character, character_id)
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")
    return character


@router.patch("/{character_id}", response_model=Character)
def update_character(character_id: int, payload: CharacterUpdate, session: Session = Depends(get_session)):
    session.execute(text("BEGIN IMMEDIATE"))
    character = session.get(Character, character_id)
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")

    if payload.name is not None and payload.name.strip() != character.name:
        character.name = _validate_name(session, payload.name, character_id)
    if "world" in payload.model_fields_set:
        character.world = (payload.world or "").strip() or None
    if payload.level is not None:
        character.level = payload.level
    if "vocation" in payload.model_fields_set:
        character.vocation = (payload.vocation or "").strip() or None

    session.add(character)
    session.commit()
    session.refresh(character)
    return character


@router.delete("/{character_id}")
def delete_character(character_id: int, session: Session = Depends(get_session)):
    session.execute(text("BEGIN IMMEDIATE"))
    character = session.get(Character, character_id)
    if not character:
        raise HTTPException(404, "Personagem não encontrado.")
    for model in (BestiaryProgress, BestiaryUpdate, BosstiaryProgress, HuntImport, PawFurProgress):
        session.execute(delete(model).where(model.character_id == character_id))
    session.delete(character)
    session.commit()
    return {"deleted_id": character_id}
