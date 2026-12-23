"""Local source-backed appearance tags. Category never determines spawn mechanism."""
import json
import re
from functools import lru_cache
from pathlib import Path
from app.services.stored_boss_references import stored_reference

SOURCE_TYPES = {'regular', 'triggered', 'raid', 'event', 'unique', 'unblockable', 'quest'}


@lru_cache(maxsize=1)
def access_catalog():
    return json.loads((Path(__file__).resolve().parents[1] / 'data/boss_appearance_access.json').read_text())['bosses']


def appearance_metadata(name):
    saved = stored_reference(name) or {}
    reference = saved.get('reference', {})
    raw = reference.get('spawn_type')
    tokens = re.split(r'[,/]', raw.casefold()) if isinstance(raw, str) else []
    types = [token.strip() for token in tokens if token.strip() in SOURCE_TYPES]
    reviewed = access_catalog().get(name.casefold(), {})
    types = list(dict.fromkeys([*types, *reviewed.get('types', [])]))
    return {'appearance_types': types,
            'appearance_sources': list(dict.fromkeys(url for url in
                (reference.get('source_url') if tokens else None, reviewed.get('source_url')) if url))}
