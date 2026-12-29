"""Reviewed combat guidance, independent of translation and character progress."""
import json
import re
from copy import deepcopy
from functools import lru_cache
from pathlib import Path

PATH=Path(__file__).resolve().parents[1]/'data/boss_combat_guides.json'


@lru_cache(maxsize=1)
def guides():
    return json.loads(PATH.read_text(encoding='utf-8'))['bosses']


def useful_strategy(value):
    if not isinstance(value,str):return None
    value=value.strip()
    clean=value.casefold().rstrip('.! ')
    if clean in {'','?','unknown','desconhecido','desconhecida','none','nenhum','nenhuma'}:return None
    if re.fullmatch(r'(see|consulte|veja)\s+.{0,100}(quest|quest\.)',value,re.I):return None
    return value


def combat_guide(name,reference):
    saved=guides().get(name.casefold())
    if saved:return {**deepcopy(saved),'coverage':'reviewed'}
    strategy=None if 'strategy' in reference.get('untranslated_fields',[]) else useful_strategy(reference.get('strategy'))
    return {'mechanics_status':'unverified','coverage':'reference_only' if strategy else 'missing',
            'summary':'A mecânica deste encontro ainda não foi verificada. Isso não significa que seja um combate sem mecânica.',
            'steps':[],'warnings':[],'reviewed_at':None,'sources':[],
            'reference_strategy':strategy}
