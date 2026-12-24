"""Community comparisons include only explicitly shared, active equipment."""
from app.services.public_character import public_character_details


def shared_equipment_comparison(mine, theirs):
    if not mine.equipment_public or not theirs.equipment_public:
        return {'status': 'private'}
    from app.services.item_catalog import EQUIPMENT
    from app.services.item_market import canonical_item_name
    result = {'status': 'shared'}
    for key, character in (('mine', mine), ('theirs', theirs)):
        equipment = public_character_details(character)['equipment']
        active = next(iter(equipment['sets']), None)
        weapon = (active or {}).get('slots', {}).get('weapon')
        reference = EQUIPMENT.get(canonical_item_name(weapon.get('catalog_name') or weapon['name'])) if weapon else None
        result[key] = {'set': active, 'weapon': reference}
    return result
