"""Character-aware checks for a saved loadout, including legacy named items."""
from fastapi import HTTPException
from pydantic import ValidationError
from copy import deepcopy
from app.schemas.equipment import CharacterEquipment
from app.services.item_catalog import EQUIPMENT
from app.services.item_market import canonical_item_name
from app.services.equipment_rules import requirement_error,hands_error


def equipment_issues(equipment,vocation,level):
    issues=[]
    for loadout in (equipment or {}).get('sets',[]):
        refs={}
        for slot,item in loadout.get('slots',{}).items():
            if item.get('enabled')is False:continue
            ref=EQUIPMENT.get(canonical_item_name(item.get('catalog_name')or item.get('name','')))
            reason=requirement_error(ref,vocation,level,slot)if ref else 'Item fora do catálogo; escolha uma referência compatível ou desative-o.'
            if reason:issues.append({'set_id':loadout['id'],'slot':slot,'name':item.get('name','Item'),'reason':reason})
            else:refs[slot]=ref
        reason=hands_error(refs.get('weapon'),refs.get('offhand'))
        if reason:issues.append({'set_id':loadout['id'],'slot':'offhand','name':refs['offhand']['name'],'reason':reason})
    return issues


def validate_character_equipment(equipment,vocation,level):
    value=equipment.model_dump()if isinstance(equipment,CharacterEquipment)else deepcopy(equipment)
    issues=equipment_issues(value,vocation,level)
    if issues:
        first=issues[0]
        raise HTTPException(422,f"{first['name']}: {first['reason']}")
    # Name-only legacy references cannot bypass authoritative catalogue stats.
    for loadout in value.get('sets',[]):
        for slot,item in loadout.get('slots',{}).items():
            ref=EQUIPMENT.get(canonical_item_name(item.get('catalog_name')or item.get('name','')))
            if ref:item['catalog_name']=ref['name']
    try:return CharacterEquipment.model_validate(value).model_dump()
    except ValidationError:
        raise HTTPException(422,'Confira a combinação de equipamentos, Tier e imbuements do conjunto.')
