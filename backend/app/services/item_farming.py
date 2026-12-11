"""Join public item drop references to curated respawns, never player hunt logs."""
import re
from urllib.parse import quote
from sqlmodel import select
from app.models import Creature, Boss
from app.services.hunt_planner import HUNT_SPOTS, DENSITY_WEIGHT
from app.services.world_map import map_point_for_spot


def creature_key(name):
    return ' '.join(re.sub(r'\s*\((?:creature|boss)\)$', '', name, flags=re.I).casefold().split())


def farming_locations(session, dropped_by):
    names={creature_key(n):n.strip() for n in dropped_by if isinstance(n,str) and n.strip()}
    identities={}
    for model,kind in ((Creature,'creature'),(Boss,'boss')):
        for name,url in session.exec(select(model.name,model.image_url)).all():
            identities.setdefault(creature_key(name),{'name':name,'image_url':url,'kind':kind})
    creatures={key:{'name':identities.get(key,{}).get('name',name),'image_url':identities.get(key,{}).get('image_url'),'kind':identities.get(key,{}).get('kind','unknown'),'source_url':'https://tibia.fandom.com/wiki/'+quote(name.replace(' ','_'),safe=''),'hunt_count':0} for key,name in names.items()}
    hunts=[]
    for spot in HUNT_SPOTS:
        if spot.confidence not in ('alta','média') or not spot.source or spot.source.strip().casefold()=='base curada beta':continue
        matches=[]
        seen=set()
        for mob in spot.creatures:
            key=creature_key(mob.name)
            if key not in creatures or key in seen:continue
            seen.add(key)
            creatures[key]['hunt_count']+=1
            matches.append({'name':creatures[key]['name'],'density':mob.density})
        if not matches:continue
        hunts.append({'slug':spot.slug,'name':spot.name,'location':spot.location,'recommended_level':spot.recommended_level,'access_notes':spot.access_notes,'confidence':spot.confidence,'source_urls':list(dict.fromkeys(re.findall(r'https://[^\s|]+',spot.source))),'map_point':map_point_for_spot(spot.slug),'creatures':matches})
    hunts.sort(key=lambda h:(-max(DENSITY_WEIGHT.get(m['density'],0) for m in h['creatures']),h['name'].casefold()))
    rows=sorted(creatures.values(),key=lambda r:(not bool(r['hunt_count']),r['name'].casefold()))
    return {'creatures':rows,'hunts':hunts,'creature_count':len(rows),'mapped_creature_count':sum(bool(r['hunt_count'])for r in rows),'hunt_count':len(hunts),'coverage':'partial'}
