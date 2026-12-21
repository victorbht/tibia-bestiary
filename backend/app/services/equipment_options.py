from datetime import datetime,timezone
from app.services.item_catalog import EQUIPMENT
from app.services.equipment_rules import vocation_family

def equipment_options(character,session=None,*,picker=False):
    family=vocation_family(character.vocation)
    rows=[]
    for item in EQUIPMENT.values():
        if item['temporary'] and not picker:continue
        if not family or character.level<=0:continue
        if item['level']>character.level or item['vocations']and family not in item['vocations']:continue
        if picker:
            from app.services.equipment_customization import customization_options
            rows.append({**item,**customization_options(item)})
        else:rows.append(item)
    from app.services.market_prices import equipment_purchase_prices
    prices=equipment_purchase_prices(session,character)if session else (character.equipment or {}).get('prices',[])
    from app.services.equipment_validation import equipment_issues
    from app.services.equipment_presets import presets_for
    return {'items':rows,'level':character.level,'vocation':character.vocation,'world':character.world,'prices':prices,'coverage':'catalogue_subset','missing_profile':not family or character.level<=0,'issues':equipment_issues(character.equipment,character.vocation,character.level),'presets':presets_for(character)if picker else []}
