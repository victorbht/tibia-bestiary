"""Editable starting points, never a universal best set or a promise of DPS.
Items and requirements always come from the same authoritative local catalogue.
"""
from app.services.equipment_rules import vocation_family,requirement_error,hands_error

PRESETS=[]

def _add(key,name,family,names,source):
    PRESETS.append({'id':key,'name':name,'family':family,'names':names,'source_url':source})


for style,early,intermediate,advanced in (
 ('Sword','Emerald Sword','Slayer of Destruction','Soulshredder'),
 ('Axe','Royal Axe','Chopper of Destruction','Falcon Battleaxe'),
 ('Club','Mycological Mace','Hammer of Destruction','Soulmaimer')):
    source='https://www.tibiawiki.com.br/wiki/High_Level_Knight_Basic_Set'
    _add('knight-base-'+style.lower(),f'Knight · {style} e escudo','knight',['Zaoan Helmet','Prismatic Armor','Zaoan Legs','Guardian Boots',early,'Mastermind Shield'],source)
    _add('knight-destruction-'+style.lower(),f'Knight · {style} de duas mãos','knight',['Zaoan Helmet','Ornate Chestplate','Ornate Legs','Depth Calcei',intermediate],source)
    _add('knight-soul-'+style.lower(),f'Knight · Falcon{" / Soul"if style!="Axe"else""} · {style}','knight',['Falcon Coif','Falcon Plate','Falcon Greaves','Depth Calcei',advanced],'https://www.tibia.gg/pt-br/articles/knight-vocation-guide')

_add('paladin-rift','Paladin · Prismatic / Rift','paladin',['Zaoan Helmet','Prismatic Armor','Prismatic Legs','Guardian Boots','Rift Bow','Soil Rat Quiver'],'https://www.tibiawiki.com.br/wiki/Paladin_Set')
_add('paladin-falcon','Paladin · Ghost / Falcon','paladin',['Lion Spangenhelm','Ghost Chestplate','Prismatic Legs','Winged Boots','Falcon Bow','Eldritch Quiver'],'https://www.tibiawiki.com.br/wiki/Paladin_Set')
for family,weapon,body,legs,source in (
 ('sorcerer','Wand of Defiance','Dawnfire Sherwani','Dawnfire Pantaloons','https://www.tibiawiki.com.br/wiki/Sorcerer_Set'),
 ('druid','Glacial Rod','Midnight Tunic','Midnight Sarong','https://www.tibiawiki.com.br/wiki/Druid_Set')):
    _add(family+'-base',family.title()+' · referência inicial',family,['Yalahari Mask','Focus Cape','Dwarven Legs','Boots of Haste',weapon,'Spellbook'],source)
    _add(family+'-falcon',family.title()+' · Gnome / Falcon',family,['Gnome Helmet',body,legs,'Boots of Haste','Falcon Wand'if family=='sorcerer'else'Falcon Rod','Lion Spellbook'],source)
_add('monk-merudri','Monk · Merudri / Bambus','monk',['Jade Conical Hat','Merudri Nanbando','Jungle Survivor Legs','Gnomish Footwraps','Bambus Jo'],'https://www.tibia.gg/pt-br/articles/monk-vocation-guide')
_add('monk-battle','Monk · Battle Mail / Cobra','monk',['Demon Mengu','Merudri Battle Mail','Mutant Hide Trousers','Eldritch Monk Boots','Cobra Bo'],'https://www.tibia.gg/pt-br/articles/monk-vocation-guide')


def presets_for(character):
    from app.services.item_catalog import EQUIPMENT
    from app.services.item_market import canonical_item_name
    from app.services.equipment_customization import customization_options
    rows=[]
    for preset in PRESETS:
        if preset['family']!=vocation_family(character.vocation):continue
        refs=[EQUIPMENT.get(canonical_item_name(name))for name in preset['names']]
        if any(ref is None for ref in refs):continue
        level=max(ref['level']for ref in refs)
        if any(requirement_error(ref,character.vocation,max(level,1),ref['slot'])for ref in refs):continue
        slots={ref['slot']:ref for ref in refs}
        if len(slots)!=len(refs)or hands_error(slots.get('weapon'),slots.get('offhand')):continue
        rows.append({'id':preset['id'],'name':preset['name'],'source_url':preset['source_url'],'required_level':level,
                     'available':character.level>=level and character.level>0,
                     'items':[{**ref,**customization_options(ref)}for ref in refs]})
    return sorted(rows,key=lambda row:(row['required_level'],row['name']))
