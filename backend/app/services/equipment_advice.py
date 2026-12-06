"""Damage dealt by creatures, not damage modifiers received by them."""
import re
from concurrent.futures import ThreadPoolExecutor
from app.services.boss_details import _cached_details
from app.services.hunt_planner import HUNT_SPOTS
import time

from app.services.equipment_attacks import attack_elements

def advice_for_spot(slug):
    spot=next((s for s in HUNT_SPOTS if s.slug==slug),None)
    if not spot: return None
    names=list(dict.fromkeys(c.name for c in spot.creatures))
    def load(name):
        try:
            detail,_=_cached_details(name,int(time.time()//3600))
            return {'name':name,'elements':detail.get('attack_elements',[]),'source_url':detail['source_url'],'updated_at':detail.get('updated_at')}
        except (OSError,ValueError,TypeError,KeyError):
            return {'name':name,'elements':[],'source_url':None,'updated_at':None}
    with ThreadPoolExecutor(max_workers=4) as pool: rows=list(pool.map(load,names))
    return {'spot':spot.name,'creatures':rows,'elements':sorted({e for row in rows for e in row['elements']}),'missing':[row['name'] for row in rows if not row['elements']]}
