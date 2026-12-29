from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import delete
from sqlmodel import Session, select

from app.database import begin_character_write, get_session
from app.models import BestiaryProgress, BestiaryUpdate, BosstiaryProgress, Character, HuntImport, PawFurProgress, SnapshotImport, ProgressChange, CharacterGoal, HuntObjective, ChallengeParticipant, WeeklyHuntTarget, ItemMarketPrice, DailyGoalRule, BossObjective
from app.schemas.common import CharacterCreate, CharacterUpdate
from app.schemas.equipment import EquipmentPriceInput, EquipmentUpgradeInput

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
    from app.services.equipment_validation import validate_character_equipment
    character = Character(
        equipment=validate_character_equipment(payload.equipment,payload.vocation,payload.level),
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
    from app.services.onboarding import activate_first_character
    activate_first_character(session,request.state.owner_id)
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


@router.post('/{character_id}/level-sync')
def sync_character_level(character_id: int, request: Request, force: bool = False,
                         session: Session = Depends(get_session)):
    from app.services.character_level import refresh_level
    return refresh_level(session, character_id, request.state.owner_id, force)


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

    previous_profile=(character.vocation,character.level)
    if 'equipment' in payload.model_fields_set:
        from app.services.equipment_validation import validate_character_equipment
        vocation=payload.vocation if 'vocation'in payload.model_fields_set else character.vocation
        level=payload.level if payload.level is not None else character.level
        # Plans are managed independently; a stale equipment editor must not erase them.
        plans=(character.equipment or {}).get('upgrade_plans',[])
        value=validate_character_equipment(payload.equipment,vocation,level) if payload.equipment else {}
        value['upgrade_plans']=plans
        character.equipment=value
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

    if 'equipment'not in payload.model_fields_set and previous_profile!=(character.vocation,character.level)and(character.equipment or {}).get('sets'):
        from app.services.equipment_validation import validate_character_equipment
        character.equipment=validate_character_equipment(character.equipment,character.vocation,character.level)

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


@router.get("/{character_id}/equipment-options")
def character_equipment_options(character_id:int,picker:bool=False,session:Session=Depends(get_session)):
    character=session.get(Character,character_id)
    if character is None:raise HTTPException(404,"Personagem não encontrado.")
    from app.services.equipment_options import equipment_options
    return equipment_options(character,session,picker=picker)

@router.put("/{character_id}/equipment-prices")
def character_equipment_prices(character_id:int,payload:EquipmentPriceInput,session:Session=Depends(get_session)):
    from datetime import datetime,timezone
    from app.services.item_catalog import EQUIPMENT
    from app.services.item_market import canonical_item_name
    begin_character_write(session)
    character=session.get(Character,character_id)
    if character is None:raise HTTPException(404,"Personagem não encontrado.")
    world=(character.world or '').strip()
    if not world:raise HTTPException(422,"Informe o mundo do personagem antes de cadastrar preços.")
    equipment=dict(character.equipment or {})
    prices={(canonical_item_name(p['name']),p['world'].casefold()):p for p in equipment.get('prices',[])}
    for entry in payload.prices:
        key=canonical_item_name(entry.name)
        if key not in EQUIPMENT:raise HTTPException(422,"Item fora do catálogo de equipamentos.")
        price_key=(key,world.casefold())
        if entry.unit_price is None:prices.pop(price_key,None)
        else:prices[price_key]={'name':EQUIPMENT[key]['name'],'world':world,'unit_price':entry.unit_price,'updated_at':datetime.now(timezone.utc).isoformat()}
    if len(prices)>1000:raise HTTPException(422,"Limite de preços atingido.")
    equipment['prices']=list(prices.values());character.equipment=equipment
    session.add(character);session.commit();session.refresh(character)
    return character

@router.get('/{character_id}/technical-sheet')
def technical_sheet(character_id:int,session:Session=Depends(get_session)):
    from datetime import datetime,timezone
    from app.services.bestiary_service import build_bestiary_rows,build_dashboard
    from app.services.bosstiary_service import build_bosstiary_rows,build_bosstiary_dashboard
    from app.services.quest_access import checklist
    from app.models import CharacterPlanning,MarketObservation
    char=session.get(Character,character_id)
    if not char:raise HTTPException(404,'Personagem não encontrado.')
    bestiary=build_bestiary_rows(session,character_id);bosses=build_bosstiary_rows(session,character_id)
    def owned(model):return [r.model_dump(exclude={'owner_id'})for r in session.exec(select(model).where(model.character_id==character_id)).all()]
    return {'schema_version':1,'exported_at':datetime.now(timezone.utc),'source':'tibia-bestiary-tracker',
        'export_type':'character-technical-sheet','character':char.model_dump(exclude={'owner_id'}),
        'bestiary':{'summary':{**build_dashboard(session,character_id)['summary'],'valid_kills':sum(min(max(r['kills'],0),max(r['kills_required'],0))for r in bestiary),'required_kills':sum(max(r['kills_required'],0)for r in bestiary)},'total_items':len(bestiary),'items':bestiary},
        'bosstiary':{'summary':build_bosstiary_dashboard(session,character_id)['summary'],'total_items':len(bosses),'items':bosses},
        'quests_and_access':checklist(session,character_id),'goals':owned(CharacterGoal),'daily_goal_rules':owned(DailyGoalRule),
        'hunt_objectives':owned(HuntObjective),'boss_objectives':owned(BossObjective),'weekly_targets':owned(WeeklyHuntTarget),
        'paw_and_fur':owned(PawFurProgress),'planning':owned(CharacterPlanning),'market_observations':owned(MarketObservation),'legacy_market_references':owned(ItemMarketPrice),
        'scope':'Ficha técnica e progresso atual. Não inclui logs brutos de hunts, histórico de alterações nem dados de autenticação. A importação existente restaura Bestiary/Bosstiary e os campos de perfil suportados; as demais seções são para consulta externa.'}


@router.get("/{character_id}/equipment-upgrades")
def equipment_upgrades(character_id:int,session:Session=Depends(get_session)):
    character=session.get(Character,character_id)
    if not character:raise HTTPException(404,"Personagem não encontrado.")
    return {'items':(character.equipment or {}).get('upgrade_plans',[])}

@router.put("/{character_id}/equipment-upgrades/{plan_id}")
def save_equipment_upgrade(character_id:int,plan_id:str,payload:EquipmentUpgradeInput,session:Session=Depends(get_session)):
    import re
    from datetime import datetime,timezone
    from app.services.equipment_validation import validate_character_equipment
    from app.services.worlds import get_worlds
    if not re.fullmatch(r'[a-zA-Z0-9_-]{1,64}',plan_id):raise HTTPException(422,"Identificador inválido.")
    world=next((w for w in get_worlds()['names']if w.casefold()==payload.world.casefold()),None)
    if world is None:raise HTTPException(422,"Selecione um mundo da lista.")
    begin_character_write(session)
    character=session.get(Character,character_id)
    if not character:raise HTTPException(404,"Personagem não encontrado.")
    target=validate_character_equipment({'active_id':payload.target.id,'sets':[payload.target.model_dump()]},character.vocation,character.level)['sets'][0]
    equipment=dict(character.equipment or {})
    plans=list(equipment.get('upgrade_plans',[]))
    if len(plans)>=20 and not any(p['id']==plan_id for p in plans):raise HTTPException(422,"Limite de 20 upgrades por personagem.")
    plan={**payload.model_dump(),'id':plan_id,'world':world,'target':target,'updated_at':datetime.now(timezone.utc).isoformat()}
    equipment['upgrade_plans']=[p for p in plans if p['id']!=plan_id]+[plan]
    character.equipment=equipment
    session.add(character);session.commit()
    return plan


@router.delete("/{character_id}/equipment-upgrades/{plan_id}")
def delete_equipment_upgrade(character_id:int,plan_id:str,session:Session=Depends(get_session)):
    begin_character_write(session)
    character=session.get(Character,character_id)
    if not character:raise HTTPException(404,"Personagem não encontrado.")
    equipment=dict(character.equipment or {})
    plans=equipment.get('upgrade_plans',[])
    if not any(p['id']==plan_id for p in plans):raise HTTPException(404,"Upgrade não encontrado.")
    equipment['upgrade_plans']=[p for p in plans if p['id']!=plan_id]
    character.equipment=equipment
    session.add(character);session.commit()
    return {'deleted':True}


@router.get("/{character_id}/equipment-upgrade-prices")
def equipment_upgrade_prices(character_id:int,world:str,session:Session=Depends(get_session)):
    from app.services.equipment_upgrades import purchase_quotes
    from app.services.worlds import get_worlds
    character=session.get(Character,character_id)
    if not character:raise HTTPException(404,"Personagem não encontrado.")
    canonical=next((w for w in get_worlds()['names']if w.casefold()==world.strip().casefold()),None)
    if not canonical:raise HTTPException(422,"Selecione um mundo da lista.")
    return {'world':canonical,'items':purchase_quotes(session,character,canonical),'price_side':'sell_offer'}


from app.services.character_cosmetics import CosmeticInput

@router.get('/{character_id}/cosmetics')
def character_cosmetics(character_id:int,session:Session=Depends(get_session)):
    from app.services.character_cosmetics import gallery
    character=session.get(Character,character_id)
    if not character:raise HTTPException(404,'Personagem não encontrado.')
    return gallery(session,character,owned=True)


@router.put('/{character_id}/cosmetics')
def save_character_cosmetics(character_id:int,payload:CosmeticInput,session:Session=Depends(get_session)):
    from app.services.character_cosmetics import gallery,update
    begin_character_write(session)
    character=session.get(Character,character_id)
    if not character:raise HTTPException(404,'Personagem não encontrado.')
    update(character,payload)
    session.add(character);session.commit();session.refresh(character)
    return gallery(session,character,owned=True)


@router.get('/{character_id}/cosmetics/{reward_id}/plan')
def cosmetic_plan(character_id:int,reward_id:str,world:str='',target:str='remaining',session:Session=Depends(get_session)):
    from app.services.cosmetic_planner import plan
    character=session.get(Character,character_id)
    if not character:raise HTTPException(404,'Personagem não encontrado.')
    return plan(session,character,reward_id,world,target)


from pydantic import BaseModel,Field,StrictInt

class JourneyPrimaryInput(BaseModel):
    model_config={'extra':'forbid'}
    primary:str|None=Field(default=None,max_length=180)
    revision:StrictInt=Field(ge=0)

@router.get('/{character_id}/journey')
def character_journey(character_id:int,session:Session=Depends(get_session)):
    from app.services.journey import overview
    character=session.get(Character,character_id)
    if not character:raise HTTPException(404,'Personagem não encontrado.')
    return overview(session,character)

@router.put('/{character_id}/journey/primary')
def journey_primary(character_id:int,payload:JourneyPrimaryInput,session:Session=Depends(get_session)):
    from app.services.journey import overview
    from app.models import CharacterPlanning
    begin_character_write(session)
    character=session.get(Character,character_id)
    if not character:raise HTTPException(404,'Personagem não encontrado.')
    data=overview(session,character)
    if payload.revision!=data['revision']:raise HTTPException(409,'A jornada mudou em outra janela. Atualize antes de salvar.')
    if payload.primary and not any(row['key']==payload.primary for row in data['items']):raise HTTPException(409,'Este objetivo não está mais pendente. Atualize a jornada.')
    row=session.get(CharacterPlanning,(character_id,'journey'))or CharacterPlanning(character_id=character_id,kind='journey')
    row.data={'primary':payload.primary};row.revision=payload.revision+1
    session.add(row);session.commit()
    return overview(session,character)
