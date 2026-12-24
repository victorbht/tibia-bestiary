"""Explicit allowlist for community profile details; never expose private loadouts/prices."""
from app.schemas.character_profile import CharacterSkills
from app.schemas.equipment import EquipmentItem
from pydantic import ValidationError


def public_character_details(character, owned=False):
    result = {'privacy': {'equipment_public': character.equipment_public,
                          'skills_public': character.skills_public, 'activity_public': character.activity_public, 'cosmetics_public': character.cosmetics_public},
              'skills': None, 'equipment': None}
    if owned or character.skills_public:
        raw = character.skills or {}
        result['skills'] = {field: value for field, value in raw.items()
                            if field in CharacterSkills.model_fields and type(value) is int and 0 <= value <= 1000}
    if owned or character.equipment_public:
        equipment = character.equipment or {}
        active = next((row for row in equipment.get('sets', []) if row.get('id') == equipment.get('active_id')), None)
        result['equipment'] = {'active_id': None, 'sets': []}
        if active:
            slots = {}
            for slot, item in active.get('slots', {}).items():
                if slot not in {'head','body','legs','feet','weapon','offhand','neck','ring','extra'} or item.get('enabled') is False:
                    continue
                # Unknown legacy attributes do not enter public combat summaries.
                try:
                    slots[slot] = EquipmentItem.model_validate(item).model_dump()
                except ValidationError:
                    continue
            result['equipment'] = {'active_id': 'equipped', 'sets': [
                {'id': 'equipped', 'name': 'Conjunto ativo', 'slots': slots}]}
    return result
