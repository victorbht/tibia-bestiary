"""Refresh equipment from the existing public TibiaData reference; preserve failed rows.

Run with Python 3: python scripts/refresh_equipment_catalog.py
Public response cache lives in the OS temporary directory, never in player data.
"""
import concurrent.futures
import json
import math
from pathlib import Path
import re
import tempfile
import time
from urllib.parse import quote
from urllib.request import Request,urlopen
from datetime import datetime,timezone

BASE='https://tibiadata.bytewizards.de/api/v1/items'
DEST=Path(__file__).resolve().parents[1]/'backend/app/data/item_catalog.json'
CACHE=Path(tempfile.gettempdir())/'tibia-equipment-reference-cache'
CATEGORIES={'Helmets':'head','Armors':'body','Legs':'legs','Boots':'feet','Shields':'offhand','Spellbooks':'offhand','Quivers':'offhand','Amulets and Necklaces':'neck','Rings':'ring','Sword Weapons':'weapon','Axe Weapons':'weapon','Club Weapons':'weapon','Fist Fighting Weapons':'weapon','Bows':'weapon','Crossbows':'weapon','Wands':'weapon','Rods':'weapon','Throwing Weapons':'weapon'}

def fetch(url):
    for attempt in range(3):
        try:
            with urlopen(Request(url,headers={'User-Agent':'TibiaTracker/reference-refresh','Accept':'application/json'}),timeout=25)as response:return json.load(response)
        except (OSError,ValueError):
            if attempt==2:raise
            time.sleep(.5*(attempt+1))

def numeric(value):
    if value is None:return None
    text=str(value).strip()
    if not re.fullmatch(r'[+-]?\d+(?:\.\d+)?',text):return None
    result=float(text)
    return int(result)if result.is_integer()else result

def reference(name):
    cached=CACHE/(quote(name,safe='')+'.json')
    try:
        if cached.exists()and time.time()-cached.stat().st_mtime<86400:
            data=json.loads(cached.read_text())
        else:
            data=fetch(BASE+'/'+quote(name,safe=''));cached.write_text(json.dumps(data))
        if data.get('name','').casefold()!=name.casefold():raise ValueError('Different item')
        return name,data
    except (OSError,ValueError):return name,None

def normalize(data,old=None):
    attrs={a['key']:a.get('value')for a in data.get('additionalAttributes',{}).get('entries',[])if isinstance(a,dict)and'key'in a}
    category=data.get('categoryName');slot=CATEGORIES.get(category)
    if slot is None:return old
    if re.search(r'\b(replica|replicas)\b',data['name'],re.I):return old
    level=numeric(data.get('levelRequired'))
    if data.get('levelRequired')not in (None,'')and level is None:return old
    if level is not None and (level<0 or level>3000):return old
    voc=str(data.get('vocation')or'').lower()
    families=[v for v in ('knight','paladin','sorcerer','druid','monk')if re.search(v,voc)]
    if voc and not families and voc not in ('all','all vocations','none'):return old
    protections={k:float(v)for k,v in re.findall(r'\b(physical|fire|earth|energy|ice|holy|death)\s*([+-]?\d+(?:\.\d+)?)\s*%',str(attrs.get('resist')or''),re.I)}
    protections={k.lower():v for k,v in protections.items()if -100<=v<=100}
    attack=numeric(data.get('attack'));armor=numeric(data.get('armor'));defense=numeric(data.get('defense'))
    elemental={k:numeric(data.get(k+'Attack'))for k in ('fire','earth','energy','ice','holy','death')if numeric(data.get(k+'Attack'))is not None}
    imbues=numeric(data.get('imbueSlots'))
    duration=attrs.get('duration');charges=attrs.get('charges')
    temporary=bool(duration or charges or re.search(r'\((activated|charged|enchanted|used)\)',data['name'],re.I))
    if old:temporary=temporary or old.get('temporary',False)
    if not old and not any(v is not None for v in (attack,armor,defense,imbues))and not protections and not data.get('attrib') and not data.get('damageType'):return None
    today=datetime.now(timezone.utc).date().isoformat()
    return dict(name=data['name'],slot=slot,level=int(level or 0),vocations=families,armor=armor,defense=defense,defense_modifier=numeric(data.get('defenseMod')),protections=protections,imbue_slots=imbues,offhand_kind='quiver'if category=='Quivers'else 'spellbook'if 'spellbook'in data['name'].lower()else'shield',temporary=temporary,duration=duration,charges=charges,bonuses=data.get('attrib'),dropped_by=[n for n in data.get('droppedBy',[])if isinstance(n,str)],notes=str(attrs.get('notes')or'')[:600],source_url=data.get('wikiUrl'),source_updated_at=data.get('lastUpdated'),checked_at=today,category=category,classification=numeric(data.get('upgradeClass')),weapon_type=data.get('weaponType')or('Fist'if category=='Fist Fighting Weapons'else None),hands=2 if data.get('hands')=='Two'else 1 if data.get('hands')=='One'else None,attack=attack,elemental_attack=elemental,damage_type=str(data.get('damageType')or'').casefold()or None,damage_range=data.get('damageRange'),range=numeric(data.get('range')),attribute_checked_at=today)

def main():
    CACHE.mkdir(exist_ok=True)
    existing=json.loads(DEST.read_text());rows={r['name'].casefold():r for r in existing['items']}
    first=fetch(BASE+'?page=1');index=first['items']
    with concurrent.futures.ThreadPoolExecutor(max_workers=5)as pool:
        for page in pool.map(lambda n:fetch(BASE+'?page='+str(n)),range(2,math.ceil(first['totalCount']/first['pageSize'])+1)):index.extend(page['items'])
    targets=[r['name']for r in index if r.get('categoryName')in CATEGORIES and r.get('objectClass')in ('Weapons','Body Equipment')]
    failures=[];added=0;verified=0
    with concurrent.futures.ThreadPoolExecutor(max_workers=6)as pool:
        for i,(name,data)in enumerate(pool.map(reference,targets),1):
            if data is None:failures.append(name);continue
            key=name.casefold();old=rows.get(key);row=normalize(data,old)
            if row:
                verified+=1
                if old is None:added+=1
                rows[key]=row
            if i%100==0:print(f'Checked {i}/{len(targets)}; new verified entries {added}',flush=True)
    if not verified:raise RuntimeError('No verified equipment; catalogue not written')
    existing['items']=sorted(rows.values(),key=lambda r:r['name'].casefold())
    existing['checked_at']=datetime.now(timezone.utc).date().isoformat()
    existing['coverage']='partial'
    DEST.write_text(json.dumps(existing,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'added':added,'total':len(rows),'unavailable':failures,'vocations':{v:sum(v in r['vocations']for r in rows.values())for v in ('knight','paladin','sorcerer','druid','monk')}},ensure_ascii=False),flush=True)

if __name__=='__main__':main()
