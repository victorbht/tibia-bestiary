"""Manual cosmetic ownership, independent from quests and Bosstiary kills."""
import json
from pathlib import Path
from typing import Literal
from fastapi import HTTPException
from pydantic import BaseModel, Field, StrictInt, model_validator
from sqlmodel import select
from app.models import Boss, QuestProgress
from app.services.quest_catalog import BY_SLUG
from app.services.quest_encounters import ENCOUNTERS
from app.services.quest_access import effective_progress

CATALOG=json.loads((Path(__file__).resolve().parents[1]/'data/cosmetic_rewards.json').read_text())
BY_ID={r['id']:r for r in CATALOG}

class RewardInput(BaseModel):
    model_config={'extra':'forbid'}
    status:Literal['unowned','wanted','in_progress','owned']
    addons:list[StrictInt]=Field(default_factory=list,max_length=2)

    @model_validator(mode='after')
    def valid_addons(self):
        if len(set(self.addons))!=len(self.addons) or any(v not in (1,2) for v in self.addons):
            raise ValueError('Addons válidos: 1 e 2, sem repetição.')
        if self.status!='owned' and self.addons:
            raise ValueError('Confirme a posse do outfit antes de registrar addons.')
        return self

class CosmeticInput(BaseModel):
    model_config={'extra':'forbid'}
    reward_id:str|None=None
    reward:RewardInput|None=None
    avatar:str|None=None

    @model_validator(mode='after')
    def valid_change(self):
        if bool(self.reward_id)!=bool(self.reward) or (not self.reward_id and 'avatar' not in self.model_fields_set):
            raise ValueError('Informe uma recompensa ou a escolha de avatar.')
        return self


def saved_rewards(character):
    raw=(character.cosmetics or {}).get('rewards',{})
    result={}
    if not isinstance(raw,dict):return result
    for key,value in raw.items():
        if key not in BY_ID:continue
        try:
            row=RewardInput.model_validate(value).model_dump()
            if BY_ID[key]['kind']=='mount' and row['addons']:continue
            result[key]=row
        except (ValueError,TypeError):continue
    return result


def avatar(character):
    key=(character.cosmetics or {}).get('avatar')
    reward=BY_ID.get(key)
    if not reward or reward['kind']!='outfit' or saved_rewards(character).get(key,{}).get('status')!='owned':return None
    file=reward['sprites'].get(character.gender)
    return {'id':key,'name':reward['name'],'file':file} if file else None


def update(character,payload):
    saved=saved_rewards(character)
    chosen=(character.cosmetics or {}).get('avatar')
    if payload.reward_id:
        reward=BY_ID.get(payload.reward_id)
        if not reward:raise HTTPException(422,'Recompensa não cadastrada.')
        if reward['kind']=='mount' and payload.reward.addons:raise HTTPException(422,'Montarias não possuem addons.')
        saved[payload.reward_id]=payload.reward.model_dump()
        if payload.reward_id==chosen and payload.reward.status!='owned':chosen=None
    if 'avatar' in payload.model_fields_set:
        chosen=payload.avatar
        if chosen is not None:
            reward=BY_ID.get(chosen)
            if not reward or reward['kind']!='outfit' or saved.get(chosen,{}).get('status')!='owned':
                raise HTTPException(422,'Escolha um outfit com posse confirmada.')
            if character.gender not in ('male','female'):raise HTTPException(422,'Defina o gênero do personagem antes de escolher o avatar.')
    character.cosmetics={'rewards':saved,'avatar':chosen}


def related_quests(slugs):
    found={}
    def add(slug):
        if slug in found or slug not in BY_SLUG:return
        quest=BY_SLUG[slug];found[slug]=quest
        for dep in quest['dependencies']:add(dep.split(':')[0])
    for slug in slugs:add(slug)
    return found


def gallery(session,character,owned=False):
    if not owned and not character.cosmetics_public:return None
    saved=saved_rewards(character)
    progress={r.quest_slug:r for r in session.exec(select(QuestProgress).where(QuestProgress.character_id==character.id)).all()} if owned else {}
    # One catalogue query; no requests to third-party sites while rendering a profile.
    bosses={b.name.casefold():b for b in session.exec(select(Boss)).all()}
    entries=[]
    for reward in CATALOG:
        state=saved.get(reward['id'],{'status':'unowned','addons':[]})
        if not owned and state['status']!='owned':continue
        quests=[]
        for slug in reward['quests']:
            q=BY_SLUG[slug]
            status,unlocked=effective_progress(q,progress.get(slug)) if owned else (None,set())
            quests.append({'slug':slug,'name':q['name'],'source_url':q['source_url'],
                           'status':status,'completed_steps':len(unlocked) if owned else None,'total_steps':len(q['milestones'])})
        encounters={}
        for slug,q in related_quests(reward['quests']).items():
            names={name for m in q['milestones']for name in m.get('bosses',[])}
            names.update(c['name']for g in ENCOUNTERS['quests'].get(slug,{}).get('groups',[]) if g['kind']=='boss'for c in g['creatures'])
            for name in sorted(names):
                boss=bosses.get(name.casefold())
                row=encounters.setdefault(name.casefold(),{'name':name,'boss_id':boss.id if boss else None,'image_url':boss.image_url if boss else None,'quests':[]})
                row['quests'].append({'slug':slug,'name':q['name'],'source_url':q['source_url']})
        entries.append({**reward,**state,'quests':quests,'bosses':list(encounters.values())})
    return {'entries':entries,'avatar':avatar(character),'public':character.cosmetics_public}
