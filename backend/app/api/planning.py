from datetime import datetime,timezone
from typing import Annotated,Literal
from pydantic import BaseModel,Field,StrictInt,model_validator
from fastapi import APIRouter,Depends,HTTPException,Query
from sqlmodel import Session,select
from app.database import get_session,begin_character_write
from app.models import Character,CharacterPlanning
from app.services.planning import CHARMS,TIERS,state,talisman_info,charm_totals,ranking
from app.services.bestiary_service import build_bestiary_rows
router=APIRouter(prefix='/characters/{character_id}/planning',tags=['planning'])
Count=Annotated[StrictInt,Field(ge=0,le=1_000_000_000)]
class Revision(BaseModel):
    model_config={'extra':'forbid'}
    revision:StrictInt=Field(ge=0)
class BountySnapshot(Revision):
    balance:Count
    damage:StrictInt=Field(ge=0,le=355)
    life:StrictInt=Field(ge=0,le=355)
    loot:StrictInt=Field(ge=0,le=355)
    bestiary:StrictInt=Field(ge=0,le=95)
    slots:StrictInt=Field(ge=0,le=4)
class BountyAction(Revision):
    action:Literal['credit','debit','upgrade']
    amount:StrictInt|None=Field(default=None,ge=1,le=1_000_000_000)
    bonus:Literal['damage','life','loot','bestiary','slots']|None=None
    note:str=Field(default='',max_length=180)
class CharmPlan(Revision):
    major:dict[str,Annotated[StrictInt,Field(ge=0,le=3)]]=Field(default_factory=dict)
    minor:dict[str,Annotated[StrictInt,Field(ge=0,le=3)]]=Field(default_factory=dict)
    promotion_echoes:Literal[0,100]=0
    @model_validator(mode='after')
    def known(self):
        for kind in ('major','minor'):
            if set(getattr(self,kind))-{c['name']for c in CHARMS[kind]}:raise ValueError('Charm fora do catálogo.')
        return self

def character(session,cid):
    char=session.get(Character,cid)
    if char is None:raise HTTPException(404,'Personagem não encontrado.')
    return char

def persist(session,cid,kind,data,revision):
    row=session.get(CharacterPlanning,(cid,kind))
    if (row.revision if row else 0)!=revision:raise HTTPException(409,'O planejamento foi alterado em outra janela. Reabra para carregar os valores atuais.')
    if row is None:row=CharacterPlanning(character_id=cid,kind=kind)
    row.data=data;row.revision=revision+1;row.updated_at=datetime.now(timezone.utc);session.add(row);session.commit()

def bounty_payload(session,cid):
    saved=state(session,cid,'bounties')
    return {**saved,'talisman':talisman_info(saved['data']),'tiers':TIERS}
@router.get('/bounties')
def get_bounties(character_id:int,session:Session=Depends(get_session)):
    character(session,character_id);return bounty_payload(session,character_id)
@router.put('/bounties')
def save_bounties(character_id:int,payload:BountySnapshot,session:Session=Depends(get_session)):
    begin_character_write(session);character(session,character_id)
    old=state(session,character_id,'bounties')['data'];data=payload.model_dump(exclude={'revision'})
    data['history']=([{'at':datetime.now(timezone.utc).isoformat(),'action':'snapshot','delta':data['balance']-old['balance'],'balance':data['balance'],'note':'Saldo e níveis conferidos no jogo'}]+old.get('history',[]))[:100]
    persist(session,character_id,'bounties',data,payload.revision);return bounty_payload(session,character_id)
@router.post('/bounties/actions')
def bounty_action(character_id:int,payload:BountyAction,session:Session=Depends(get_session)):
    begin_character_write(session);character(session,character_id)
    data=dict(state(session,character_id,'bounties')['data']);delta=0
    if payload.action=='upgrade':
        if not payload.bonus or payload.amount is not None:raise HTTPException(422,'Escolha apenas o bônus a aprimorar.')
        info=talisman_info(data)
        cost=info['next_slot_cost']if payload.bonus=='slots'else next(r['next_cost']for r in info['bonuses']if r['key']==payload.bonus)
        if cost is None:raise HTTPException(422,'Nível máximo alcançado.')
        if data['balance']<cost:raise HTTPException(422,'Saldo de Bounty Points insuficiente.')
        delta=-cost;data[payload.bonus]+=1
    else:
        if payload.amount is None or payload.bonus is not None:raise HTTPException(422,'Informe somente a quantidade de pontos.')
        delta=payload.amount*(1 if payload.action=='credit'else -1)
    if not 0<=data['balance']+delta<=1_000_000_000:raise HTTPException(422,'Saldo fora do limite permitido.')
    data['balance']+=delta
    data['history']=([{'at':datetime.now(timezone.utc).isoformat(),'action':payload.action,'bonus':payload.bonus,'delta':delta,'balance':data['balance'],'note':payload.note}]+data.get('history',[]))[:100]
    persist(session,character_id,'bounties',data,payload.revision);return bounty_payload(session,character_id)
@router.get('/bounties/ranking')
def get_ranking(character_id:int,level:int=Query(ge=1,le=3000),tier:Literal['beginner','adept','expert','master']='beginner',session:Session=Depends(get_session)):
    char=character(session,character_id)
    if level<TIERS[tier]['level']:raise HTTPException(422,'Nível abaixo do mínimo desta categoria.')
    return {'items':ranking(session,char,level,tier),'tier':TIERS[tier],'notice':'Índice relativo, não kills/h. Densidade qualitativa e dificuldade do Bestiary; não considera DPS, skills ou lotação. Confirme a criatura entre as ofertas no Task Board. Pools raros e eventos foram excluídos por falta de dados completos.','method':'100 × (densidade / 4) ÷ dificuldade × (1 − 0,35 × level sugerido / level informado). Principal=4, alta=3, média=2, baixa=1; Easy=1, Medium=2, Hard=3, Challenging=4.'}
@router.get('/charms')
def get_charms(character_id:int,session:Session=Depends(get_session)):
    character(session,character_id);saved=state(session,character_id,'charms')
    earned=sum(r['total_charm_points_earned']for r in build_bestiary_rows(session,character_id))
    return {**saved,'catalog':CHARMS,'totals':charm_totals(saved['data'],earned)}
@router.put('/charms')
def save_charms(character_id:int,payload:CharmPlan,session:Session=Depends(get_session)):
    begin_character_write(session);character(session,character_id)
    persist(session,character_id,'charms',payload.model_dump(exclude={'revision'}),payload.revision)
    return get_charms(character_id,session)
