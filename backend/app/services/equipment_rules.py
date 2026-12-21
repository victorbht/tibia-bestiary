"""Shared equipment requirements. General-use items stay available to all vocations.
Rod/wand families: tibiawiki.com.br/wiki/Rods and /wiki/Wands.
Quivers: tibiawiki.com.br/wiki/Quivers; explicit item requirements take priority.
"""

def vocation_family(value):
    value=' '.join((value or '').lower().split())
    return {'elite knight':'knight','royal paladin':'paladin','master sorcerer':'sorcerer','elder druid':'druid','exalted monk':'monk'}.get(value,value if value in ('knight','paladin','sorcerer','druid','monk')else None)


def required_vocations(item):
    if item.get('vocations'):return list(item['vocations'])
    category=item.get('category')
    if category=='Rods':return ['druid']
    if category=='Wands':return ['sorcerer']
    if category=='Fist Fighting Weapons':return ['monk']
    if category=='Quivers'or item.get('offhand_kind')=='quiver':return ['paladin']
    if category=='Spellbooks'or item.get('offhand_kind')=='spellbook':return ['sorcerer','druid']
    return []


def requirement_error(item,vocation,level,slot):
    if item['slot']!=slot:return 'Item incompatível com este slot.'
    family=vocation_family(vocation)
    if not family or level<=0:return 'Informe a vocação e o level do personagem.'
    requirements=required_vocations(item)
    if requirements and family not in requirements:return 'Item incompatível com a vocação do personagem.'
    if item['level']>level:return f"Requer level {item['level']}."
    return None


def hands_error(weapon,offhand):
    if not weapon or not offhand:return None
    if offhand.get('offhand_kind')=='quiver':
        if weapon.get('category')not in ('Bows','Crossbows'):return 'Aljava requer bow ou crossbow.'
    elif weapon.get('hands')==2:return 'Arma de duas mãos ocupa o espaço do escudo ou spellbook.'
    return None
