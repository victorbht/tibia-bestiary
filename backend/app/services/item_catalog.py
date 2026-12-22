"""Shared, source-labelled item references. No player progress is used as a drop source."""
import json,re
from functools import lru_cache
from pathlib import Path
from datetime import datetime,timezone,timedelta
from urllib.parse import quote
from urllib.request import Request,urlopen
from sqlmodel import select
from app.models import ItemReference
from app.services.item_market import canonical_item_name
from app.services.item_relevance import item_relevance,_IMBUEMENT_GROUPS
from app.services.delivery_tasks import DELIVERY_TASKS
from app.services.quest_catalog import QUESTS
from app.services.boss_details import plain_wiki
from app.services.equipment_rules import required_vocations

CATALOG=json.loads((Path(__file__).resolve().parents[1]/'data/item_catalog.json').read_text())
EQUIPMENT={canonical_item_name(i['name']):{**i,'vocations':required_vocations(i)}for i in CATALOG['items']}
_REFERENCE_PATH=Path(__file__).resolve().parents[1]/'data/item_references.json'
REFERENCE_CATALOG=json.loads(_REFERENCE_PATH.read_text())if _REFERENCE_PATH.exists()else {'items':[]}
REFERENCES={canonical_item_name(i['name']):i for i in REFERENCE_CATALOG['items']}
from app.services.rattica_reference import DATA as RATTICA
EQUIPMENT.update({canonical_item_name(i['name']):{**i,'vocations':required_vocations(i)}for i in RATTICA['equipment']})
REFERENCES.update({canonical_item_name(i['name']):i for i in RATTICA['items']})
ITEM_GROUPS={'products':{'Creature Products'},'consumables':{'Food','Liquids','Runes'},'containers':{'Containers'},'valuables':{'Valuables','Metals'},'tools':{'Tools','Keys','Kitchen Tools','Painting Equipment','Musical Instruments','Taming Items'},'tokens':{'Game Tokens'}}

QUEST_REQUIREMENT_TEXT=' '.join(m['requirement']for q in QUESTS for m in q['milestones']).casefold()
NAMES={canonical_item_name(n):n for n in ['Tibia Coin','Gold Token','Silver Token',*[r['name']for r in REFERENCES.values()],*DELIVERY_TASKS,*[n for names in _IMBUEMENT_GROUPS.values()for n in names],*[i['name']for i in CATALOG['items']]]}

@lru_cache(maxsize=12000)
def quest_links(name):
    key=canonical_item_name(name);links=[]
    if key in RATTICA['item_relations']:
        return [{'name':'I Smell a Rat','slug':'i-smell-a-rat','source_url':'https://www.tibiawiki.com.br/wiki/I_Smell_a_Rat_Quest','relation':'mentioned_in_reference','details':RATTICA['item_relations'][key]['details']}]
    equipment=EQUIPMENT.get(key)
    if key not in QUEST_REQUIREMENT_TEXT and 'quest'not in str((equipment or{}).get('notes','')).casefold():return []
    for q in QUESTS:
        mentions=[m for m in q['milestones'] if re.search(r'(?<!\w)'+re.escape(key)+r'(?!\w)',m['requirement'].casefold())]
        if mentions: links.append({'name':q['name'],'slug':q['slug'],'source_url':q['source_url'],'relation':'mentioned_in_checklist','details':[m['requirement']for m in mentions]})
        elif (seed:=EQUIPMENT.get(key)) and re.search(r'(?<!\w)'+re.escape(q['name'].split(' · ')[0].removeprefix('The ').casefold())+r' quest\b',seed.get('notes','').casefold()):
            links.append({'name':q['name'],'slug':q['slug'],'source_url':seed['source_url'],'relation':'mentioned_in_reference','details':['A referência deste item menciona esta quest. Consulte a fonte para distinguir requisito, recompensa ou outro uso.']})
    return links

def safe_notes(raw):
    value=(plain_wiki(raw)or'')[:600]
    return None if any(token in value for token in ('{{','}}','[[',']]')) else value or None

def item_summary(name):
    equipment=EQUIPMENT.get(canonical_item_name(name))
    reference=REFERENCES.get(canonical_item_name(name),{});asset_id=reference.get('image_asset_id')
    return {'name':name,'equipment':equipment,'tags':item_relevance(name),'category':equipment.get('category')if equipment else reference.get('category'),'image_url':f'https://tibiadata.bytewizards.de/api/v1/assets/{asset_id}'if type(asset_id)is int else reference.get('image_url')}

def search_catalog(session,q='',kind='all',offset=0,limit=24,**filters):
    names=dict(NAMES)
    for key,name in session.exec(select(ItemReference.item_name,ItemReference.display_name)).all():names[key]=name
    needle=canonical_item_name(q);rows=[]
    for key,name in sorted(names.items(),key=lambda row:(bool(needle)and not row[0].startswith(needle),row[0])):
        if needle and needle not in key:continue
        row=item_summary(name)
        if kind=='equipment' and not row['equipment']:continue
        if kind=='imbuement' and not any(t['key']=='imbuement'for t in row['tags']):continue
        if kind in ITEM_GROUPS and row['category']not in ITEM_GROUPS[kind]and not(kind=='tokens'and key in ('tibia coin','gold token','silver token')):continue
        if kind=='quest' and row['category']!='Quest Items' and not any(t['key']=='weekly_task'for t in row['tags']) and not quest_links(name):continue
        eq=row['equipment']
        active=any(v is not None and v!='' for v in filters.values())
        if active:
            if not eq:continue
            if filters.get('slot') and eq['slot']!=filters['slot']:continue
            if filters.get('category') and eq.get('category')!=filters['category']:continue
            if filters.get('vocation') and eq['vocations'] and filters['vocation'] not in eq['vocations']:continue
            if filters.get('level_min') is not None and eq['level']<filters['level_min']:continue
            if filters.get('level_max') is not None and eq['level']>filters['level_max']:continue
            if filters.get('imbue_min') is not None and (eq.get('imbue_slots') is None or eq['imbue_slots']<filters['imbue_min']):continue
            if filters.get('classification') is not None and eq.get('classification')!=filters['classification']:continue
            if filters.get('element') and eq.get('elemental_attack',{}).get(filters['element'],0)<=0 and eq.get('damage_type')!=filters['element']:continue
            if filters.get('protection') and eq['protections'].get(filters['protection'],0)<=0:continue
            if filters.get('attribute') and filters['attribute'].casefold() not in str(eq.get('bonuses')or'').casefold():continue
            for prop in ('armor','defense','attack'):
                threshold=filters.get(prop+'_min')
                if threshold is not None and (eq.get(prop) is None or eq[prop]<threshold):break
            else:
                rows.append(row)
            continue
        rows.append(row)
    return {'items':rows[offset:offset+limit],'total':len(rows),'offset':offset,'limit':limit,'equipment_count':len(EQUIPMENT),'reference_count':len(REFERENCES),'checked_at':CATALOG['checked_at'],'facets':{'categories':sorted({e['category'] for e in EQUIPMENT.values() if e.get('category')}),'classifications':sorted({e['classification'] for e in EQUIPMENT.values() if e.get('classification') is not None})}}

def details(session,name):
    key=canonical_item_name(name);seed=EQUIPMENT.get(key)
    if seed:
        return {**item_summary(seed['name']),'dropped_by':seed['dropped_by'],'quests':quest_links(seed['name']),'notes':safe_notes(seed['notes']),'source_url':seed['source_url'],'checked_at':seed['checked_at'],'source_updated_at':seed['source_updated_at'],'coverage':'partial'}
    cached=session.get(ItemReference,key)
    old=json.loads(cached.payload_json)if cached else None
    if old:old={**old,**item_summary(old.get('name',name))}
    reference=REFERENCES.get(key,{})
    snapshot=reference.get('details')
    if snapshot:
        seed_result={**item_summary(reference['name']),'dropped_by':snapshot['dropped_by'],'quests':quest_links(reference['name']),'notes':safe_notes(snapshot.get('notes')),'source_url':reference.get('source_url'),'checked_at':snapshot['checked_at'],'source_updated_at':snapshot.get('source_updated_at'),'coverage':'partial'}
        if key in RATTICA['item_relations']:return seed_result
        if old is None or str(old.get('checked_at',''))<snapshot['checked_at']:old=seed_result
    if old:
        try:
            checked=datetime.fromisoformat(old['checked_at'].replace('Z','+00:00')).replace(tzinfo=timezone.utc)
            if checked>datetime.now(timezone.utc)-timedelta(days=7):return old
        except (TypeError,ValueError,KeyError):pass
    session.rollback()
    try:
        req=Request('https://tibiadata.bytewizards.de/api/v1/items/'+quote(name,safe=''),headers={'User-Agent':'TibiaTracker/1.0','Accept':'application/json'})
        with urlopen(req,timeout=12)as response:data=json.load(response)
        if canonical_item_name(str(data.get('name','')))!=key:raise ValueError('Referência de outro item.')
        attrs={a['key']:a.get('value')for a in ((data.get('additionalAttributes')or{}).get('entries')or[])if isinstance(a,dict)and'key'in a}
        drops=data.get('droppedBy')or[]
        result={**item_summary(data['name']),'dropped_by':[n for n in drops if isinstance(n,str)and len(n)<=150],'quests':quest_links(data['name']),'notes':safe_notes(attrs.get('notes')),'source_url':'https://tibia.fandom.com/wiki/'+quote(data['name'].replace(' ','_'),safe=''),'checked_at':datetime.now(timezone.utc).isoformat(),'source_updated_at':data.get('lastUpdated'),'coverage':'partial'}
        from sqlalchemy.dialects.postgresql import insert as pg_insert
        from sqlalchemy.dialects.sqlite import insert as sqlite_insert
        insert=pg_insert if session.bind.dialect.name=='postgresql'else sqlite_insert
        values={'item_name':key,'display_name':data['name'],'payload_json':json.dumps(result,ensure_ascii=False),'checked_at':datetime.now(timezone.utc)}
        session.execute(insert(ItemReference).values(**values).on_conflict_do_update(index_elements=['item_name'],set_=values));session.commit()
        return result
    except (OSError,ValueError,TypeError,KeyError):
        if old:return {**old,'stale':True}
        return {**item_summary(NAMES.get(key,name)),'dropped_by':[],'quests':quest_links(name),'notes':None,'source_url':reference.get('source_url'),'checked_at':reference.get('checked_at'),'source_updated_at':reference.get('source_updated_at'),'coverage':'unavailable'}
