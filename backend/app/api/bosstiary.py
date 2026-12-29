from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from app.database import get_session, begin_character_write
from app.services.progress_history import capture_state, record_change
from app.models import Boss, Character, BossObjective
from app.schemas.common import BossProgressUpdate
from app.services.bosstiary_service import (
    BossSyncError,
    build_bosstiary_dashboard,
    build_bosstiary_rows,
    set_boss_progress_absolute,
    sync_bosstiary_catalog,
)

router = APIRouter(tags=["bosstiary"])


@router.get("/bosses", response_model=list[Boss])
def list_bosses(session: Session = Depends(get_session)):
    return session.exec(select(Boss).order_by(Boss.name)).all()


@router.post("/admin/bosses/sync")
def sync_boss_catalog(session: Session = Depends(get_session)):
    try:
        return sync_bosstiary_catalog(session)
    except BossSyncError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc


@router.get("/characters/{character_id}/bosstiary")
def get_bosstiary(character_id: int, session: Session = Depends(get_session)):
    character = session.get(Character, character_id)
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")
    return {
        "character": character,
        "items": build_bosstiary_rows(session, character_id),
    }


@router.get("/characters/{character_id}/bosstiary/dashboard")
def get_bosstiary_dashboard(character_id: int, session: Session = Depends(get_session)):
    if not session.get(Character, character_id):
        raise HTTPException(status_code=404, detail="Character not found")
    return build_bosstiary_dashboard(session, character_id)


@router.patch("/characters/{character_id}/bosstiary/{boss_id}")
def set_manual_boss_progress(
    character_id: int,
    boss_id: int,
    payload: BossProgressUpdate,
    session: Session = Depends(get_session),
):
    if not session.get(Character, character_id):
        raise HTTPException(status_code=404, detail="Character not found")
    boss = session.get(Boss, boss_id)
    if not boss:
        raise HTTPException(status_code=404, detail="Boss not found")

    begin_character_write(session)
    before = capture_state(session, character_id)
    previous, new_value = set_boss_progress_absolute(
        session=session,
        character_id=character_id,
        boss=boss,
        kills=payload.kills,
    )
    change = record_change(session, character_id, before, "manual_bosstiary", f"Ajuste de {boss.name}")
    from app.services.completion_rewards import completion_rewards
    rewards = completion_rewards(session, character_id, before, change)
    session.commit()

    return {"boss": boss.name, "previous_kills": previous, "new_kills": new_value, "completion_rewards": rewards}


@router.get("/bosses/{boss_id}/drops")
def boss_drops(boss_id: int, session: Session = Depends(get_session)):
    from app.services.creature_loot import get_creature_loot
    boss=session.get(Boss,boss_id)
    if boss is None:
        raise HTTPException(404, "Boss não encontrado.")
    try:
        return get_creature_loot(boss.name)
    except (OSError, ValueError, TypeError):
        raise HTTPException(502, "Drops do boss indisponíveis no momento. Tente novamente.")


@router.get("/bosses/{boss_id}/reference")
def boss_reference(boss_id: int, session: Session = Depends(get_session)):
    from app.services.boss_details import get_boss_reference
    boss=session.get(Boss,boss_id)
    if boss is None:
        raise HTTPException(404,"Boss não encontrado")
    name=boss.name
    session.rollback()  # Release the read connection before external reference/translation requests.
    try:
        return get_boss_reference(name)
    except (OSError,ValueError,TypeError):
        raise HTTPException(502,"Referência do boss indisponível no momento. Tente novamente.")


@router.get("/bosses/{boss_id}/details")
def boss_details(boss_id: int, session: Session = Depends(get_session)):
    from app.services.boss_details import get_boss_details
    from urllib.error import HTTPError, URLError
    import json
    boss = session.get(Boss, boss_id)
    if not boss:
        raise HTTPException(status_code=404, detail="Boss não encontrado")
    name=boss.name
    session.rollback()
    try:
        return get_boss_details(name, session=session)
    except (HTTPError, URLError, TimeoutError, OSError, ValueError, json.JSONDecodeError):
        raise HTTPException(status_code=502, detail="Referência do boss indisponível no momento. Tente novamente.")


@router.get("/characters/{character_id}/boss-objectives")
def boss_objectives(character_id: int, session: Session = Depends(get_session)):
    if session.get(Character, character_id) is None:
        raise HTTPException(404, "Personagem não encontrado")
    ids = session.exec(select(BossObjective.boss_id).where(BossObjective.character_id == character_id).order_by(BossObjective.boss_id)).all()
    return {"boss_ids": ids}


@router.put("/characters/{character_id}/boss-objectives/{boss_id}")
def save_boss_objective(character_id: int, boss_id: int, session: Session = Depends(get_session)):
    begin_character_write(session)
    if session.get(Character, character_id) is None or session.get(Boss, boss_id) is None:
        raise HTTPException(404, "Personagem ou boss não encontrado")
    if session.get(BossObjective, (character_id, boss_id)) is None:
        session.add(BossObjective(character_id=character_id, boss_id=boss_id))
    session.commit()
    return {"boss_id": boss_id, "saved": True}


@router.delete("/characters/{character_id}/boss-objectives/{boss_id}")
def remove_boss_objective(character_id: int, boss_id: int, session: Session = Depends(get_session)):
    begin_character_write(session)
    if session.get(Character, character_id) is None:
        raise HTTPException(404, "Personagem não encontrado")
    row = session.get(BossObjective, (character_id, boss_id))
    if row is not None:
        session.delete(row)
    session.commit()
    return {"boss_id": boss_id, "saved": False}
