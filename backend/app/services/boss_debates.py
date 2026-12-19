"""Reviewed, original-language boss dialogue. Never translates game replies."""
from copy import deepcopy
from functools import lru_cache
import json
from pathlib import Path


@lru_cache(maxsize=1)
def catalog():
    return json.loads((Path(__file__).resolve().parents[1]/'data/boss_debates.json').read_text(encoding='utf-8'))


def get_boss_debate(name):
    return deepcopy(catalog().get(name.casefold()))
