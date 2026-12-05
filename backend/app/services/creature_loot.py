"""Reference drops with existing relevance tags; independent of player hunt data."""
from functools import lru_cache
import json
import time
from urllib.parse import quote
from urllib.request import Request, urlopen
from app.services.boss_details import BASE, plain_wiki
from app.services.item_relevance import item_relevance


def normalize_loot(payload, name):
    if not isinstance(payload, dict) or str(payload.get('name', '')).casefold() != name.casefold():
        raise ValueError('Creature reference mismatch')
    raw = payload.get('lootStatistics')
    if raw is not None and not isinstance(raw, list):
        raise ValueError('Invalid loot reference')
    items, seen = [], set()
    for row in (raw or [])[:1000]:
        if not isinstance(row, dict):
            continue
        item_name = plain_wiki(row.get('itemName'))
        if not item_name or len(item_name)>200 or any(token in item_name for token in ('{{','}}','|')):
            continue
        key = item_name.casefold()
        if key in seen:
            continue
        seen.add(key)
        items.append({'name':item_name, 'tags':item_relevance(item_name),
                      'rarity':row.get('rarity') if isinstance(row.get('rarity'),str) else None})
    items.sort(key=lambda item:(not bool(item['tags']),item['name'].casefold()))
    return {'name':name,'items':items,'relevant_count':sum(bool(item['tags']) for item in items),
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
