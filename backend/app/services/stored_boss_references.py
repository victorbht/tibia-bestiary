"""Published Portuguese descriptions. Never translates or calls external services."""
import json
from functools import lru_cache
from pathlib import Path
from app.services.reference_language import TEXT_FIELDS,SPAWN_TYPES,translation_key,numbers

PATH=Path(__file__).resolve().parents[1]/'data/boss_references_pt.json'


@lru_cache(maxsize=1)
def catalog():
    from app.services.rattica_reference import DATA
    entries = {**json.loads(PATH.read_text(encoding='utf-8'))['bosses'], **DATA['boss_references']}
    overrides = json.loads(PATH.with_name('boss_guide_overrides.json').read_text(encoding='utf-8'))['bosses']
    for name, patch in overrides.items():
        if name not in entries:
            continue
        previous = entries[name]
        entries[name] = {**previous, **patch,
                         'reference': {**previous['reference'], **patch.get('reference', {})},
                         'portuguese': {**previous.get('portuguese', {}), **patch.get('portuguese', {})}}
    return entries


def stored_reference(name):return catalog().get(name.casefold())


def localize_stored(entry,cached=None):
    details=entry['reference'];terms=entry.get('terms',())
    original={key:details.get(key)for key in TEXT_FIELDS}
    result={**details,'original_texts':original,'translated_fields':[],'untranslated_fields':[],
            'text_language':'pt-BR','description_mode':'stored','description_updated_at':entry.get('prepared_at')}
    for key,value in original.items():
        if not value:continue
        saved=entry.get('portuguese',{}).get(key)or(cached or{}).get(translation_key(value,terms))
        if key=='spawn_type' and not saved:
            parts=[p.strip()for p in value.split(',')]
            if all(p.casefold()in SPAWN_TYPES for p in parts):saved=', '.join(SPAWN_TYPES[p.casefold()]for p in parts)
        if saved and numbers(saved)==numbers(value):
            result[key]=saved;result['translated_fields'].append(key)
        else:result['untranslated_fields'].append(key)
    if result['untranslated_fields']:result['text_language']='mixed'if result['translated_fields']else'en'
    return result
