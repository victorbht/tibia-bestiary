"""Reference drops with existing relevance tags; independent of player hunt data."""
from functools import lru_cache
import json
import time
from urllib.parse import quote
from urllib.request import Request, urlopen
from app.services.boss_details import BASE, plain_wiki
from app.services.item_relevance import item_relevance


RARITY_KEYS={'always':'always','common':'common','uncommon':'uncommon','semi rare':'semi-rare','rare':'rare','very rare':'very rare'}
RARE_KEYS={'rare','very rare'}


def rarity_key(value):
    if not isinstance(value,str):return None
    return RARITY_KEYS.get(' '.join(value.casefold().replace('-',' ').replace('_',' ').split()))


def normalize_loot(payload, name):
    if not isinstance(payload, dict) or str(payload.get('name', '')).casefold() != name.casefold():
        raise ValueError('Creature reference mismatch')
    raw = payload.get('lootStatistics')
    if raw is not None and not isinstance(raw, list):
        raise ValueError('Invalid loot reference')
    items, seen = [], {}
    for row in (raw or [])[:1000]:
        if not isinstance(row, dict):
            continue
        item_name = plain_wiki(row.get('itemName'))
        if not item_name or len(item_name)>200 or any(token in item_name for token in ('{{','}}','|')):
            continue
        key = item_name.casefold()
        rarity=row.get('rarity') if isinstance(row.get('rarity'),str) else None
        normalized_rarity=rarity_key(rarity)
        if key in seen:
            existing=seen[key]
            if normalized_rarity and not existing['rarity_conflict']:
                if existing['rarity_key'] and existing['rarity_key']!=normalized_rarity:
                    existing.update(rarity=None,rarity_key=None,is_rare=False,rarity_conflict=True)
                elif not existing['rarity_key']:
                    existing.update(rarity=rarity,rarity_key=normalized_rarity,is_rare=normalized_rarity in RARE_KEYS)
            continue
        item={'name':item_name, 'tags':item_relevance(item_name), 'rarity':rarity,
              'rarity_key':normalized_rarity,'is_rare':normalized_rarity in RARE_KEYS,'rarity_conflict':False}
        seen[key]=item;items.append(item)
    items.sort(key=lambda item:(not bool(item['tags']),item['name'].casefold()))
    return {'name':name,'items':items,'relevant_count':sum(bool(item['tags']) for item in items),
            'rare_count':sum(item['is_rare']for item in items),
            'highlight_count':sum(bool(item['tags'])or item['is_rare']for item in items),
            'reference_available':raw is not None,'source':'TibiaData / TibiaWiki',
            'source_url':'https://tibia.fandom.com/wiki/'+quote(name.replace(' ','_'),safe=''),
            'updated_at':payload.get('lastUpdated')}


@lru_cache(maxsize=512)
def _cached_loot(name,hour):
    request=Request(BASE+quote(name,safe=''),headers={'User-Agent':'TibiaTracker/1.0','Accept':'application/json'})
    with urlopen(request,timeout=12) as response:
        return normalize_loot(json.load(response),name)


def get_creature_loot(name):
    return _cached_loot(name,int(time.time()//3600))
