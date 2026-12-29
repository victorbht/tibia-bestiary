from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app.database import get_session, begin_character_write
from app.services.progress_history import capture_state, record_change
from app.models import Character, Creature
from app.schemas.common import ManualProgressUpdate
from app.services.bestiary_service import (
    build_bestiary_rows,
    build_dashboard,
    set_progress_absolute,
)

router = APIRouter(prefix="/characters/{character_id}/bestiary", tags=["bestiary"])


@router.get("")
def get_bestiary(character_id: int, session: Session = Depends(get_session)):
    character = session.get(Character, character_id)
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")

    items = build_bestiary_rows(session, character_id)
    total_charm = sum(item["total_charm_points_earned"] for item in items)

    return {
        "character": character,
        "total_charm_points": total_charm,
        "items": items,
    }


@router.get("/dashboard")
def get_dashboard(character_id: int, session: Session = Depends(get_session)):
    if not session.get(Character, character_id):
        raise HTTPException(status_code=404, detail="Character not found")
    return build_dashboard(session, character_id)


@router.patch("/{creature_id}")
def set_manual_progress(
    character_id: int,
    creature_id: int,
    payload: ManualProgressUpdate,
    session: Session = Depends(get_session),
):
    if not session.get(Character, character_id):
        raise HTTPException(status_code=404, detail="Character not found")
    creature = session.get(Creature, creature_id)
    if not creature:
        raise HTTPException(status_code=404, detail="Creature not found")

    begin_character_write(session)
    before = capture_state(session, character_id)
    previous, new_value = set_progress_absolute(
        session=session,
        character_id=character_id,
        creature=creature,
        kills=payload.kills,
        source="manual",
        echo_warden_completed=payload.echo_warden_completed,
        animus_mastery=payload.animus_mastery,
    )
    change = record_change(session, character_id, before, "manual_bestiary", f"Ajuste de {creature.name}")
    from app.services.completion_rewards import completion_rewards
    rewards = completion_rewards(session, character_id, before, change)
    session.commit()

    return {"creature": creature.name, "previous_kills": previous, "new_kills": new_value, "completion_rewards": rewards}
