from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel,Field,StrictInt,StrictBool
from typing import Literal
from fastapi.responses import RedirectResponse
from sqlmodel import Session
from sqlmodel import select
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.database import get_session
from app.models import Character, HuntImport
from app.schemas.common import HuntAnalyserInput, HuntSpotInput, HuntKillUpdate, HuntLootEdits, MarketPriceInput
from app.services.hunt_impact import hunt_impact
from app.services.market_prices import save_market_price
from app.services.hunt_service import (
    build_hunt_preview,
    build_loot_item_tracker,
    get_hunt_import_detail,
    import_hunt_analyser,
    list_hunt_imports,
    rollback_hunt_import,
    resolve_item_sprite_url,
    sync_loot_item_npc_values,
    update_hunt_import_kill,
    update_hunt_loot,
    _build_import_summary,
)

router = APIRouter(prefix="/characters/{character_id}/hunt-analyser", tags=["hunt-analyser"])


class HuntTransferInput(BaseModel):
    destination_character_id:StrictInt=Field(gt=0)
    include_paw_fur:StrictBool=False
    overlap_mode:Literal['difference','distinct']='difference'


class HuntTransferConfirmation(HuntTransferInput):
    token:str=Field(pattern=r'^[0-9a-f]{64}$')
    confirm_distinct_sessions:StrictBool=False


@router.post('/imports/{import_id}/transfer/preview')
def transfer_preview(character_id:int,import_id:int,payload:HuntTransferInput,request:Request,session:Session=Depends(get_session)):
    from app.services.hunt_transfer import preview_transfer
    return preview_transfer(session,character_id,import_id,payload.destination_character_id,payload.include_paw_fur,getattr(request.state,'owner_id',None),overlap_mode=payload.overlap_mode)


@router.post('/imports/{import_id}/transfer')
def transfer_import(character_id:int,import_id:int,payload:HuntTransferConfirmation,request:Request,session:Session=Depends(get_session)):
    from app.services.hunt_transfer import transfer_hunt
    from sqlalchemy.exc import IntegrityError
    try:return transfer_hunt(session,character_id,import_id,payload.destination_character_id,payload.token,payload.include_paw_fur,getattr(request.state,'owner_id',None),confirm_distinct_sessions=payload.confirm_distinct_sessions,overlap_mode=payload.overlap_mode)
    except IntegrityError:
        session.rollback()
        raise HTTPException(409,'A hunt ou o destino mudou durante a transferência. Atualize o histórico e confira uma nova prévia.')


@router.get("/weekly-kills")
def weekly_kills_summary(character_id: int, tz: str = "America/Sao_Paulo", day: date | None = None,
                         session: Session = Depends(get_session)):
    if not session.get(Character, character_id):
        raise HTTPException(404, "Personagem não encontrado.")
    from app.services.weekly_kills import weekly_kills
    return weekly_kills(session, character_id, tz, day)


@router.get("/daily-kills")
def daily_kills(character_id: int, day: date, tz: str = "America/Sao_Paulo", session: Session = Depends(get_session)):
    if not session.get(Character, character_id):
        raise HTTPException(404, "Character not found")
    try:
        zone = ZoneInfo(tz)
    except (ZoneInfoNotFoundError, ValueError):
        raise HTTPException(400, "Invalid timezone")
    start = datetime.combine(day, time.min, zone).astimezone(timezone.utc).replace(tzinfo=None)
    end = datetime.combine(day + timedelta(days=1), time.min, zone).astimezone(timezone.utc).replace(tzinfo=None)
    hunts = session.exec(select(HuntImport).where(
        HuntImport.character_id == character_id,
        HuntImport.created_at >= start,
        HuntImport.created_at < end,
    )).all()
    creatures = {}
    for hunt in hunts:
        for row in _build_import_summary(session, hunt)["summary"]["significant_creatures"]:
            entry = creatures.setdefault(row["creature_id"], {**row, "kills": 0})
            entry["kills"] += row["kills"]
    rows = sorted(creatures.values(), key=lambda row: (-row["kills"], row["name"]))
    return {"significant_kills": sum(row["kills"] for row in rows), "creatures": rows}


@router.post("/preview")
def preview(character_id: int, payload: HuntAnalyserInput, session: Session = Depends(get_session)):
    if not session.get(Character, character_id):
        raise HTTPException(status_code=404, detail="Character not found")
    result = build_hunt_preview(session, character_id, payload.text)
    result["impact"] = hunt_impact(session, character_id, payload.text, [])
    return result


@router.post("/import")
def import_hunt(character_id: int, payload: HuntAnalyserInput, session: Session = Depends(get_session)):
    if not session.get(Character, character_id):
        raise HTTPException(status_code=404, detail="Character not found")

    result = import_hunt_analyser(
        session,
        character_id,
        payload.text,
        [adjustment.model_dump() for adjustment in payload.adjustments],
        [update.model_dump() for update in payload.paw_fur_updates],
        include_impact=True,
        loot_adjustments=[row.model_dump() for row in payload.loot_adjustments],
        spot_slug=payload.spot_slug,
    )
    if result.get("error") == "invalid_loot_adjustment":
        raise HTTPException(400, "Ajuste de loot inválido. Confira os itens e quantidades.")
    if result.get("error") == "invalid_adjustment":
        raise HTTPException(status_code=400, detail="Invalid Hunt Analyser adjustment")
    if result.get("error") == "invalid_paw_fur_update":
        raise HTTPException(status_code=400, detail="Invalid Paw and Fur update")
    if result["duplicate"]:
        raise HTTPException(status_code=409, detail="This Hunt Analyser has already been imported")
    return {
        "imported": result["imported"],
        "unmatched": result["unmatched"],
        "significant_kills": result["significant_kills"],
        "paw_fur_imported": result["paw_fur_imported"],
        "impact": result["impact"],
        "completion_rewards": result.get("completion_rewards", []),
    }


@router.post("/impact")
def preview_impact(character_id: int, payload: HuntAnalyserInput, session: Session = Depends(get_session)):
    return hunt_impact(session, character_id, payload.text, [row.model_dump() for row in payload.adjustments])


@router.get("/spots")
def get_spot_options(character_id: int, session: Session = Depends(get_session)):
    if not session.get(Character, character_id):
        raise HTTPException(404, "Personagem não encontrado.")
    from app.services.hunt_spots import spot_options
    return spot_options(session, character_id)


@router.patch("/imports/{import_id}/spot")
def associate_spot(character_id: int, import_id: int, payload: HuntSpotInput, session: Session = Depends(get_session)):
    from app.database import begin_character_write
    from app.services.hunt_spots import validate_spot, spot_info
    from app.services.progress_history import capture_state, record_change
    validate_spot(payload.spot_slug)
    begin_character_write(session)
    hunt = session.get(HuntImport, import_id)
    if hunt is None or hunt.character_id != character_id:
        raise HTTPException(404, "Hunt não encontrada.")
    before = capture_state(session, character_id, hunt_id=import_id)
    hunt.spot_slug = payload.spot_slug
    session.add(hunt)
    record_change(session, character_id, before, "hunt_spot", "Associação da hunt a um spot", hunt_id=import_id)
    session.commit()
    return {"spot_slug": hunt.spot_slug, "spot": spot_info(hunt.spot_slug)}


@router.get("/history")
def paginated_history(character_id: int, page: int = Query(1, ge=1),
                      page_size: int = Query(25, ge=1, le=50), spot_slug: str | None = Query(None, max_length=160), since: datetime | None = None, until: datetime | None = None, session: Session = Depends(get_session)):
    if not session.get(Character, character_id):
        raise HTTPException(404, "Personagem não encontrado.")
    from app.services.hunt_history import history_page
    if any(value is not None and value.tzinfo is None for value in (since,until)):
        raise HTTPException(422,'As datas do filtro devem incluir fuso horário.')
    if since is not None and until is not None and since>=until:
        raise HTTPException(422,'O início deve ser anterior ao fim do período.')
    return history_page(session, character_id, page, page_size, spot_slug, since=since, until=until)


@router.get("/imports")
def list_imports(character_id: int, session: Session = Depends(get_session)):
    if not session.get(Character, character_id):
        raise HTTPException(status_code=404, detail="Character not found")
    return list_hunt_imports(session, character_id)


@router.get("/loot-items")
def loot_item_tracker(character_id: int, session: Session = Depends(get_session)):
    if not session.get(Character, character_id):
        raise HTTPException(status_code=404, detail="Character not found")
    return build_loot_item_tracker(session, character_id)


@router.post("/loot-items/npc-values/sync")
def sync_loot_npc_values(character_id: int, session: Session = Depends(get_session)):
    if not session.get(Character, character_id):
        raise HTTPException(status_code=404, detail="Character not found")
    return sync_loot_item_npc_values(session, character_id)


@router.get("/item-sprites/{item_name}")
def item_sprite(character_id: int, item_name: str, session: Session = Depends(get_session)):
    if not session.get(Character, character_id):
        raise HTTPException(status_code=404, detail="Character not found")
    image_url = resolve_item_sprite_url(item_name)
    if image_url is None:
        raise HTTPException(status_code=404, detail="Item sprite not found")
    return RedirectResponse(image_url, status_code=307)


@router.get("/imports/{import_id}")
def get_import(character_id: int, import_id: int, session: Session = Depends(get_session)):
    if not session.get(Character, character_id):
        raise HTTPException(status_code=404, detail="Character not found")
    result = get_hunt_import_detail(session, character_id, import_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Hunt import not found")
    return result


@router.patch("/imports/{import_id}/items")
def update_import_item(
    character_id: int,
    import_id: int,
    payload: HuntKillUpdate,
    session: Session = Depends(get_session),
):
    if not session.get(Character, character_id):
        raise HTTPException(status_code=404, detail="Character not found")
    result = update_hunt_import_kill(
        session,
        character_id,
        import_id,
        creature_id=payload.creature_id,
        name=payload.name,
        kills=payload.kills,
    )
    if result is None:
        raise HTTPException(status_code=404, detail="Hunt import not found")
    if result.get("error") == "missing_target":
        raise HTTPException(status_code=400, detail="Creature id or name is required")
    if result.get("error") == "item_not_found":
        raise HTTPException(status_code=404, detail="Hunt item not found")
    if result.get("error") == "duplicate":
        raise HTTPException(status_code=409, detail="Edited Hunt Analyser duplicates another import")
    return result


@router.delete("/imports/{import_id}/rollback")
def rollback_import(character_id: int, import_id: int, session: Session = Depends(get_session)):
    if not session.get(Character, character_id):
        raise HTTPException(status_code=404, detail="Character not found")
    result = rollback_hunt_import(session, character_id, import_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Hunt import not found")
    return result


@router.patch("/imports/{import_id}/loot-items")
def edit_hunt_loot(character_id: int, import_id: int, payload: HuntLootEdits, session: Session = Depends(get_session)):
    result = update_hunt_loot(session, character_id, import_id, [row.model_dump() for row in payload.updates])
    if result is None:
        raise HTTPException(404, "Hunt não encontrada.")
    if result.get("error"):
        raise HTTPException(400, "Ajuste de loot inválido. Confira os itens e quantidades.")
    return result


@router.put("/loot-items/market-price")
def put_market_price(character_id: int, payload: MarketPriceInput, session: Session = Depends(get_session)):
    result = save_market_price(session, character_id, payload.name, payload.price)
    if result is None:
        raise HTTPException(404, "Personagem não encontrado.")
    if result.get("error"):
        raise HTTPException(400, "Informe um nome de item válido.")
    return result
