import json,re
from pathlib import Path
from sqlmodel import select
from app.models import Creature,CharacterPlanning
from app.services.hunt_spots import available_spots
from app.services.hunt_service import normalize_name
from app.services.bestiary_service import build_bestiary_rows
CHARMS=json.loads((Path(__file__).resolve().parents[1]/'data/charms.json').read_text())
TIERS={'beginner':{'level':1,'points':3,'kills':[50,100],'difficulties':['easy']},'adept':{'level':30,'points':7,'kills':[100,200],'difficulties':['easy','medium']},'expert':{'level':150,'points':16,'kills':[200,400],'difficulties':['medium','hard']},'master':{'level':400,'points':27,'kills':[300,600],'difficulties':['hard','challenging']}}
BOUNTY_SOURCE='https://www.tibiaweekly.com.br/ferramentas/bounty-talisman'

def state(session,cid,kind):
    row=session.get(CharacterPlanning,(cid,kind))
    default={'balance':0,'damage':0,'life':0,'loot':0,'bestiary':0,'slots':0,'history':[]}if kind=='bounties'else{'major':{},'minor':{},'promotion_echoes':0}
    return {'data':row.data if row else default,'revision':row.revision if row else 0}

def talisman_step(kind,n):
    if kind=='bestiary':return 5+12*n
    if n<15:return 5+12*n
    if n<55:return 175+2*(n-15)
    return 259+6*(n-55)

def talisman_info(data):
    rows=[]
    for key in ('damage','life','loot','bestiary'):
        n=data[key];limit=95 if key=='bestiary'else 355
        bonus=5+n if key=='bestiary'else 2.5+min(n,15)*.5+min(max(n-15,0),40)*.25+max(n-55,0)*.1
        rows.append({'key':key,'upgrades':n,'bonus':round(bonus,2),'max_upgrades':limit,'next_cost':talisman_step(key,n)if n<limit else None,'invested':sum(talisman_step(key,i)for i in range(n))})
    return {'bonuses':rows,'slots':data['slots']+1,'next_slot_cost':(data['slots']+1)*300 if data['slots']<4 else None,'invested':sum(r['invested']for r in rows)+sum(i*300 for i in range(1,data['slots']+1)),'source':BOUNTY_SOURCE}

def charm_totals(data,earned):
    major=sum(sum(c['costs'][:data['major'].get(c['name'],0)])for c in CHARMS['major'])
    echoes=data['promotion_echoes']+sum(sum([50,100,200][:n])for n in data['major'].values())
    minor=sum(sum(c['costs'][:data['minor'].get(c['name'],0)])for c in CHARMS['minor'])
    return {'major_cost':major,'major_earned':earned,'major_remaining':earned-major,'minor_earned':echoes,'minor_cost':minor,'minor_remaining':echoes-minor}

def ranking(session,char,level,tier):
    byname={normalize_name(c.name):c for c in session.exec(select(Creature)).all()}
    progress={r['creature_id']:r for r in build_bestiary_rows(session,char.id)}
    rows={};weights={'principal':4,'alta':3,'média':2,'baixa':1};effort={'easy':1,'medium':2,'hard':3,'challenging':4}
    for spot in available_spots():
        if 'evento sazonal' in spot.tags:continue
        match=re.match(r'^(\d+)\s*\+',spot.recommended_level)
        if not match:continue
        required=int(match.group(1))
        if required>level:continue
        for mob in spot.creatures:
            c=byname.get(normalize_name(mob.name));difficulty=(c.difficulty or '').casefold()if c else ''
            if not c or difficulty not in TIERS[tier]['difficulties']:continue
            # Ordinary kill thresholds only. Rare pools cannot be established from this catalogue.
            if c.kills_required not in (500,1000,2500,5000):continue
            density=weights.get(mob.density,1)
            score=round(100*(density/4)/(effort[difficulty])*(1-min(required/level,1)*.35),1)
            option={'slug':spot.slug,'name':spot.name,'density':mob.density,'recommended_level':spot.recommended_level,'score':score,'source':spot.source,'access_notes':spot.access_notes}
            row=rows.setdefault(c.id,{'creature_id':c.id,'name':c.name,'image_url':c.image_url,'difficulty':c.difficulty,'completed':progress.get(c.id,{}).get('completed',False),'spots':[]})
            row['spots'].append(option)
    for row in rows.values():
        row['spots'].sort(key=lambda s:(-s['score'],s['name']));row['score']=row['spots'][0]['score'];row['spots']=row['spots'][:3]
    return sorted(rows.values(),key=lambda r:(-r['score'],r['name']))[:100]
