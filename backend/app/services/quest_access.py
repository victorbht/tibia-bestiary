import json
from datetime import datetime,timezone
from fastapi import HTTPException
from sqlmodel import select
from app.database import begin_character_write
from app.services.world_map import map_point_for_spot
from app.models import Character,QuestProgress
from app.services.quest_guide import enrich_guide
from app.services.quest_encounters import attach_encounters
from app.services.quest_catalog import QUESTS,BY_SLUG,MILESTONES,SPOT_REQUIREMENTS,BOSS_REQUIREMENTS,SPOT_CONDITIONS,BOSS_CONDITIONS,COMMUNITY_SOURCE


def effective_progress(definition,row):
    """Shared checklist semantics, including catalogs expanded after an old completion."""
    selected=set(json.loads(row.unlocked_json)) if row else set()
    valid={m['slug'] for m in definition['milestones']}
    selected &= valid
    status=row.status if row else 'unknown'
    if status=='completed':
        if definition.get('completion_uses_saved_milestones') and selected!=valid:
            status='in_progress'
        else:selected=valid
    return status,selected


def checklist(session,character_id):
    character=session.get(Character,character_id)
    if character is None:raise HTTPException(404,'Personagem não encontrado.')
    rows={row.quest_slug:row for row in session.exec(select(QuestProgress).where(QuestProgress.character_id==character_id)).all()}
    items=[];unlocked=set()
    for definition in QUESTS:
        row=rows.get(definition['slug'])
        status,selected=effective_progress(definition,row)
        unlocked.update(f"{definition['slug']}:{slug}" for slug in selected)
        items.append({**definition,'milestones':[{**m,'map_spots':[{**map_point_for_spot(slug),'spot_slug':slug} for slug in m['spots'] if map_point_for_spot(slug)]} for m in definition['milestones']],'status':status,'unlocked':sorted(selected)})
    def access(keys,conditions=()):
        needed=[{'key':key,'quest_slug':MILESTONES[key][0]['slug'],'quest_name':MILESTONES[key][0]['name'],'title':MILESTONES[key][1]['title'],'unlocked':key in unlocked} for key in keys]
        status='unlocked' if all(r['unlocked'] for r in needed) else 'unknown' if all(rows.get(r['quest_slug']) is None for r in needed if not r['unlocked']) else 'pending'
        return {'status':'conditional' if status=='unlocked' and conditions else status,'requirements':needed,'conditions':list(conditions)}
    spot_access={slug:access(SPOT_REQUIREMENTS.get(slug,()),SPOT_CONDITIONS.get(slug,())) for slug in dict.fromkeys([*SPOT_REQUIREMENTS,*SPOT_CONDITIONS])}
    boss_access={name:access(BOSS_REQUIREMENTS.get(name,()),BOSS_CONDITIONS.get(name,())) for name in dict.fromkeys([*BOSS_REQUIREMENTS,*BOSS_CONDITIONS])}
    enrich_guide(items,unlocked,spot_access,boss_access)
    attach_encounters(items,session)
    return {'character':{'id':character.id,'name':character.name,'level':character.level,'gender':character.gender},'quests':items,
            'summary':{'quests':len(items),'completed':sum(i['status']=='completed' for i in items),'unlocked':len(unlocked),'milestones':len(MILESTONES)},
            'spot_access':spot_access,'boss_access':boss_access,'community_source':COMMUNITY_SOURCE}


def save_checklist(session,character_id,slug,status,unlocked):
    begin_character_write(session)
    if session.get(Character,character_id) is None:raise HTTPException(404,'Personagem não encontrado.')
    definition=BY_SLUG.get(slug)
    if not definition:raise HTTPException(404,'Quest fora do catálogo.')
    valid={m['slug'] for m in definition['milestones']}
    if not set(unlocked)<=valid:raise HTTPException(422,'Um dos acessos não pertence a esta quest.')
    if status=='completed':unlocked=sorted(valid)
    if status in ('unknown','not_started') and unlocked:raise HTTPException(422,'Uma quest não iniciada ou não informada não pode ter acessos marcados.')
    if definition['exclusive_group'] and status not in ('unknown','not_started'):
        others=[q['slug'] for q in QUESTS if q['slug']!=slug and q['exclusive_group']==definition['exclusive_group']]
        conflict=session.exec(select(QuestProgress).where(QuestProgress.character_id==character_id,QuestProgress.quest_slug.in_(others),QuestProgress.status.in_(['in_progress','completed']))).first()
        if conflict:raise HTTPException(409,'A outra facção dos djinns já está registrada neste personagem. Revise esse registro antes de escolher outra facção.')
    row=session.get(QuestProgress,(character_id,slug))
    if status=='unknown':
        if row:session.delete(row)
    else:
        row=row or QuestProgress(character_id=character_id,quest_slug=slug)
        row.status=status;row.unlocked_json=json.dumps(sorted(set(unlocked)));row.updated_at=datetime.now(timezone.utc)
        session.add(row)
    session.commit()
    return checklist(session,character_id)
