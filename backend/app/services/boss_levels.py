"""Reviewed level gates and contextual recommendations; never inferred from boss category."""
import json
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def level_catalog():
    data = json.loads((Path(__file__).resolve().parents[1] / 'data/boss_levels.json').read_text())
    return {name.casefold(): {**{key: value for key, value in group.items() if key != 'bosses'},
                              'level_reviewed_at': data['reviewed_at']}
            for group in data['groups'] for name in group['bosses']}


def boss_level_metadata(name):
    return {'required_level': None, 'recommended_level': None, 'level_note': None,
            'level_source_url': None, 'level_reviewed_at': None,
            **level_catalog().get(name.casefold(), {})}
