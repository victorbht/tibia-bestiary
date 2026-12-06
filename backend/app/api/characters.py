from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import delete
from sqlmodel import Session, select

from app.database import begin_character_write, get_session
from app.models import BestiaryProgress, BestiaryUpdate, BosstiaryProgress, Character, HuntImport, PawFurProgress, SnapshotImport, ProgressChange, CharacterGoal, HuntObjective, ChallengeParticipant, WeeklyHuntTarget, ItemMarketPrice, DailyGoalRule, BossObjective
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
def create_character(payload: CharacterCreate, request: Request, session: Session = Depends(get_session)):
    begin_character_write(session)
    character = Character(
        equipment=payload.equipment.model_dump(),
        gender=payload.gender,
        skills=payload.skills.model_dump(exclude_none=True),
        owner_id=request.state.owner_id,
        guild_public=bool(request.state.owner_id) and payload.guild_public,
        is_main=session.exec(select(Character).where(Character.owner_id == request.state.owner_id)).first() is None,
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
def list_characters(request: Request, session: Session = Depends(get_session)):
    query = select(Character).order_by(Character.name)
    if request.state.owner_id:
        query = query.where(Character.owner_id == request.state.owner_id)
    return session.exec(query).all()


@router.get("/{character_id}", response_model=Character)
def get_character(character_id: int, session: Session = Depends(get_session)):
    character = session.get(Character, character_id)
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")
    return character


@router.post("/{character_id}/main", response_model=Character)
def set_main_character(character_id: int, request: Request, session: Session = Depends(get_session)):
    begin_character_write(session)
    character = session.get(Character, character_id)
    if character is None or character.owner_id != request.state.owner_id:
        raise HTTPException(404, "Personagem não encontrado.")
    for row in session.exec(select(Character).where(Character.owner_id == request.state.owner_id)):
        row.is_main = row.id == character_id
        session.add(row)
    session.commit()
    session.refresh(character)
    return character


@router.patch("/{character_id}", response_model=Character)
def update_character(character_id: int, payload: CharacterUpdate, session: Session = Depends(get_session)):
    begin_character_write(session)
    character = session.get(Character, character_id)
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")

    if 'equipment' in payload.model_fields_set:
        character.equipment=payload.equipment.model_dump() if payload.equipment else {}
    if 'gender' in payload.model_fields_set:
        character.gender=payload.gender
    if 'skills' in payload.model_fields_set:
        if payload.skills is None:
            character.skills={}
        else:
            updated=dict(character.skills or {})
            for key,value in payload.skills.model_dump(exclude_unset=True).items():
                if value is None:updated.pop(key,None)
                else:updated[key]=value
            character.skills=updated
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
    begin_character_write(session)
    character = session.get(Character, character_id)
    if not character:
        raise HTTPException(404, "Personagem não encontrado.")
    from app.services.character_cleanup import delete_character_records
    delete_character_records(session,[character_id])
    if character.is_main:
        replacement = session.exec(select(Character).where(
            Character.owner_id == character.owner_id, Character.id != character_id
        ).order_by(Character.name, Character.id)).first()
        if replacement:
            replacement.is_main = True
            session.add(replacement)
    session.delete(character)
    session.commit()
    return {"deleted_id": character_id}


@router.get("/{character_id}/equipment-advice/{spot_slug}")
def equipment_advice(character_id: int, spot_slug: str, session: Session = Depends(get_session)):
    if session.get(Character,character_id) is None:
        raise HTTPException(404,"Personagem não encontrado.")
    session.rollback()  # Release the read connection before external reference requests.
    from app.services.equipment_advice import advice_for_spot
    result=advice_for_spot(spot_slug)
    if result is None: raise HTTPException(404,"Local não encontrado.")
    return result
